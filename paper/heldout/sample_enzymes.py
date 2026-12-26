#!/usr/bin/env python3
"""Draw the held-out enzyme sample exactly as paper/heldout/PROTOCOL.md states.

    python paper/heldout/sample_enzymes.py --list      # ranking only, no network
    python paper/heldout/sample_enzymes.py --fetch     # fetch pages, 10 s apart

--list writes paper/heldout/ranking.tsv (rank, hash, EC). --fetch walks the
ranking, stores each page as paper/heldout/pages/brenda_<ec>.html.gz and
appends one line per page to paper/heldout/fetch_log.tsv (EC, UTC time,
bytes, sha256 of the uncompressed page, Km rows parsed, eligible). It is
resumable: a page already on disk is not fetched again.

BRENDA data are CC BY 4.0 (Chang et al. 2021, Nucleic Acids Res. 49:D498).
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import hashlib
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SALT = "caterva-heldout-2026-12-24:"
EC_RE = re.compile(r"(?<![\d.])\d+\.\d+\.\d+\.\d+(?![\d.])")
TARGET, MAX_FETCH, MIN_KM_ROWS, WAIT_S = 40, 200, 10, 10.0


def population() -> list[str]:
    idx = json.load(gzip.open(ROOT / "caterva/enzymes/data/enzyme_index.json.gz"))
    return sorted(idx["enzymes"])


def contacted() -> set[str]:
    """EC numbers whose text occurs in a tracked file outside the excluded paths."""
    out = subprocess.run(
        ["git", "grep", "-I", "-o", "-h", "-E", r"[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+",
         "--", ".", ":(exclude)caterva/enzymes/data", ":(exclude)paper"],
        cwd=ROOT, capture_output=True, text=True, check=False).stdout
    return set(EC_RE.findall(out))


def ranking() -> list[tuple[str, str]]:
    seen = contacted()
    pool = [ec for ec in population() if ec not in seen]
    return sorted((hashlib.sha256((SALT + ec).encode()).hexdigest(), ec) for ec in pool)


def km_rows(html: str, ec: str = "0.0.0.0") -> int:
    sys.path.insert(0, str(ROOT / "Tests"))
    import brenda_client  # Caterva's own table parser, every organism, every compound
    return len(brenda_client.parse_brenda_km_html(
        html, ec, [], target_organism=None, require_substrate_match=False))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--fetch", action="store_true")
    args = ap.parse_args()
    rank = ranking()
    (HERE / "ranking.tsv").write_text(
        "rank\tsha256\tec\n" + "".join(f"{i}\t{h}\t{ec}\n" for i, (h, ec) in enumerate(rank, 1)))
    print(f"population {len(population())}, excluded for contact {len(contacted())}, ranked {len(rank)}")
    if not args.fetch:
        return 0
    pages = HERE / "pages"
    pages.mkdir(exist_ok=True)
    log = HERE / "fetch_log.tsv"
    done: dict[str, str] = {}
    if log.exists():
        for line in log.read_text().splitlines()[1:]:
            f = line.split("\t")
            done[f[0]] = f[-1]
    else:
        log.write_text("ec\tfetched_utc\tbytes\tsha256\tkm_rows\teligible\n")
    eligible = sum(1 for v in done.values() if v == "yes")
    fetched = len(done)
    for _h, ec in rank:
        if eligible >= TARGET or fetched >= MAX_FETCH:
            break
        if ec in done:
            continue
        url = f"https://www.brenda-enzymes.org/enzyme.php?ecno={ec}"
        req = urllib.request.Request(url, headers={"User-Agent": "kinetics-benchmark/1.0 (research; one page per 10 s)"})
        body = None
        for attempt in range(4):  # a connection error is not a fetched page: retry, then record
            try:
                body = urllib.request.urlopen(req, timeout=300).read()
                break
            except urllib.error.HTTPError as exc:
                if exc.code == 404:  # BRENDA serves no page for this EC number: read, and ineligible
                    body = b""
                    break
                print(f"{ec}: attempt {attempt + 1} failed: HTTP {exc.code}", flush=True)
                time.sleep(WAIT_S * (attempt + 1))
            except Exception as exc:
                print(f"{ec}: attempt {attempt + 1} failed: {type(exc).__name__}", flush=True)
                time.sleep(WAIT_S * (attempt + 1))
        if body is None:
            with (HERE / "fetch_errors.tsv").open("a") as fh:
                fh.write(f"{ec}\t{dt.datetime.now(dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ}\tfour attempts failed\n")
            print(f"STOP: {ec} could not be fetched in four attempts; the walk stops here so no enzyme is skipped", flush=True)
            return 1
        html = body.decode("utf-8", "replace")
        try:
            n = km_rows(html, ec)
        except Exception as exc:
            n = -1
            print(f"{ec}: parser raised {type(exc).__name__}: {exc}")
        ok = n >= MIN_KM_ROWS
        if ok:
            with gzip.open(pages / f"brenda_{ec}.html.gz", "wb") as fh:
                fh.write(body)
        with log.open("a") as fh:
            fh.write(f"{ec}\t{dt.datetime.now(dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ}\t{len(body)}\t"
                     f"{hashlib.sha256(body).hexdigest()}\t{n}\t{'yes' if ok else 'no'}\n")
        fetched += 1
        eligible += ok
        print(f"{fetched:3d} {ec:14s} km_rows={n:5d} eligible={ok} ({eligible}/{TARGET})", flush=True)
        time.sleep(WAIT_S)
    print(f"fetched {fetched}, eligible {eligible}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
