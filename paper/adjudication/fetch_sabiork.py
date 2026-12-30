"""Fetch SABIO-RK kinetic-law entries for the primary papers behind the benchmark rows.

SABIO-RK curates enzyme kinetic data by hand and records, as a curated field
rather than as free text, whether the measured enzyme was the wild type.  The
benchmark rows carry the PubMed id of the paper BRENDA took them from, so for
any paper both databases curated there are two independent hand readings of the
same primary source.  That is the comparison this file's data feeds.

LICENCE.  SABIO-RK is licensed for non-commercial internal research and
academic purposes only, and asks to be cited wherever its data are used.  That
is a different and narrower licence than BRENDA's CC BY 4.0.  So:

* the raw records this script downloads are written to a cache directory that
  is NOT tracked in git, and no SABIO-RK record is redistributed by this
  repository;
* what the repository stores is the derived per-row comparison, which is this
  work's own measurement rather than SABIO-RK's data;
* the manuscript cites SABIO-RK, as the licence requires.

Anyone can rebuild the cache by running this script, which is what makes the
comparison reproducible without redistributing the source.

The site's robots.txt disallows crawling.  This script is not a crawler: it
calls the JSON export endpoint that the database's own front end calls, once
per primary paper, at one request every two seconds, with a cap on the total.
Re-running it is cheap because every answer is cached on disk.
"""

from __future__ import annotations

import json
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
CACHE = HERE / "sabiork_cache"
BASE = "https://sabiork.h-its.org/export-api/sabio/kinlaw-entry/json"

#: One request every this many seconds.  The database is a small academic
#: group's server and this script asks it 450 questions.
DELAY = 2.0
#: Refuse to make more than this many requests in one run, so that a bug in the
#: caller cannot turn into a flood.
MAX_REQUESTS = 1200
#: A generic client name.  Deliberately not an address: the person running this
#: is not named to the server.
AGENT = "caterva-benchmark/0.7 (academic use; contact via the repository)"


def _get(pmid: str, page: int) -> dict:
    url = BASE + "?" + urllib.parse.urlencode({"q": f"PubMedID:{pmid}", "page": page})
    request = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch(pmid: str, budget: list) -> dict:
    """Every entry SABIO-RK holds for one PubMed id, from the cache or the net.

    The cache holds the answer for a paper SABIO-RK does not have as well as for
    one it does: an empty answer is a real finding and asking twice for it would
    waste the server's time.
    """
    path = CACHE / f"{pmid}.json"
    if path.exists():
        return json.loads(path.read_text())
    entries, page, meta = [], 1, None
    while True:
        if budget[0] <= 0:
            raise RuntimeError(f"request cap of {MAX_REQUESTS} reached at pmid {pmid}")
        budget[0] -= 1
        time.sleep(DELAY)
        try:
            answer = _get(pmid, page)
        except urllib.error.HTTPError as error:
            if error.code == 404:
                answer = {"meta": {"total_count": 0, "total_pages": 0}, "data": []}
            else:
                raise
        meta = answer.get("meta") or {}
        entries.extend(answer.get("data") or [])
        if page >= int(meta.get("total_pages") or 0):
            break
        page += 1
    record = {"pubmed_id": pmid, "total_count": meta.get("total_count"), "entries": entries}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record))
    return record


def main(argv: list) -> int:
    pmids = [line.strip() for line in pathlib.Path(argv[1]).read_text().splitlines() if line.strip().isdigit()]
    budget = [MAX_REQUESTS]
    held, missing = 0, 0
    for i, pmid in enumerate(pmids, 1):
        record = fetch(pmid, budget)
        if record["entries"]:
            held += 1
        else:
            missing += 1
        if i % 25 == 0 or i == len(pmids):
            print(f"  {i}/{len(pmids)} papers; {held} in SABIO-RK, {missing} not", flush=True)
    print(f"{held} of {len(pmids)} primary papers are curated by SABIO-RK as well as BRENDA")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
