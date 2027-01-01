#!/usr/bin/env python3
"""Held-out benchmark run, as paper/heldout/PROTOCOL.md and DEVIATIONS.md state.

    .venv/bin/python paper/heldout/run_heldout.py            # live on a cache miss
    .venv/bin/python paper/heldout/run_heldout.py --offline  # cache only, no socket

Computes NO score. It enumerates the queries, runs the three policies, writes
what each returned, and emits the blind labelling tasks.

SAMPLE
------
Every EC number with `eligible == yes` in paper/heldout/fetch_log.tsv, page
paper/heldout/pages/brenda_<ec>.html.gz. Each page's sha256 is compared with
the log; a page is decoded as UTF-8 with undecodable bytes replaced, as
sample_enzymes.py decoded it to count Km rows.

ROWS
----
For each page and quantity (Km: "KM Values", kcat: "Turnover Numbers",
Ki: "Ki Values"), every row Caterva's parser yields for any organism and any
compound, exactly as paper/benchmark/run_devset.py reads the development pages:

    brenda_client.parse_brenda_km_html(html, ec, target_substrates=[],
        target_organism=None, fallback_uniprot=None,
        require_substrate_match=False, table_label=<the table>)

A row's identity is (EC, quantity, index in that list, 0-based), written
"<ec>:<quantity>:r<index>". A row policy C carried that this any-organism
parse does not yield (the parser recognises an organism cell by a
genus-and-epithet pattern when no organism is asked for, and by the asked
organism when one is) is given the id "<ec>:<quantity>:x<n>", is written to
heldout_rows.csv with in_any_organism_parse = 0, and gets a labelling task.

QUERIES (PROTOCOL.md "Queries"; nothing hand-picked)
----------------------------------------------------
Candidates: the distinct (organism cell, compound name) pairs, verbatim, of the
rows of that quantity that have a compound name (run_devset.has_compound_name:
a row whose compound cell is missing carries no name to ask for).
Rank: sha256(ec + "|" + quantity + "|" + organism + "|" + compound), ascending
hex, first 5. Readings the protocol left open, fixed here before any policy
was run on a held-out page:

  * `quantity` in the hashed string is spelled as the protocol spells the
    three quantities: "Km", "kcat", "Ki".
  * The string is hashed as UTF-8.
  * Unanswerable query: the first organism of Homo sapiens, Mus musculus,
    Rattus norvegicus, Escherichia coli, Saccharomyces cerevisiae that "has no
    rows for that quantity", with the compound of the first-ranked query. An
    organism has rows when any row of that table (any compound, named or not)
    has an organism cell equal to the name, or beginning with the name followed
    by a space (a strain or subspecies), case-insensitively. If all five have
    rows, or the table has no candidate pair, there is no unanswerable query
    for that EC and quantity, and that is recorded.

POLICIES
--------
B1  first row, in parser order, whose compound name contains the query compound
    as a substring; any organism.
B2  first row whose organism cell equals the query organism and whose compound
    name equals the query compound.
    (Both case-insensitive and whitespace-normalised, both over rows that have
    a compound name: run_devset.norm, the development-set rule.)
C   fallback_logic.resolve_kinetic_value(ec, organism, compound,
        html_provider=<the stored page>, quantity=q, allow_cross_species=False,
        search_literature=False)
    with every other argument at its default: UniProt (fallback accession),
    NCBI Taxonomy (organism id; words of the commentary) and PubChem (buffer
    identity) are asked for real. This is the call scripts/report_lab.py makes
    for `scripts/cite.py --ec E --organism O --substrate S --quantity q`
    without --fixture, with these differences:

      1. the page is read from paper/heldout/pages/ instead of fetched;
      2. search_literature=False. The flag is read once, after the exact and
         any-organism tiers have returned (fallback_logic.py, the single
         `if not search_literature:`), so it cannot change which value is
         returned or whether one is; it changes a refusal's `source`
         ("not_found" instead of possibly "literature_candidates") and skips
         the PubMed/CORE candidate-paper search;
      3. every GET of http_retry.retry_get goes through a disk cache
         (paper/heldout/http_cache/, the format of http_retry's own
         recordings) with a pause before each live request and up to two
         extra attempts on a transport error; the product has no disk cache
         and does not retry a timeout. Only definitive answers are stored
         (below 500 and not 429), so a re-run asks again for what failed. A
         host that answers that this network address is on its blacklist is
         not asked again in that run: its refusal is handed back for every
         later request to it, without retry_get's back-off wait. Requests,
         failures and such hosts are counted per query (c_requests_failed =
         attempts that failed; c_hosts_failed = hosts with a request whose
         last attempt in that query failed) and in heldout_run_meta.json;
      4. the resolver is called directly, once per query, in one process, not
         through report_lab.run_payload (no document, no simulation), so
         http_retry's per-process memo spans queries;
      5. fallback_logic.citation_from_brenda_entry is wrapped to see which row
         was carried (behaviour unchanged);
      6. the organism is passed through caterva.compose.organisms
         .normalise_organism as cite.py does; every query it changes is listed
         in heldout_run_meta.json.

    A resolver exception is recorded as status "exception"; an answer whose
    row could not be identified as "answered_unidentified". Neither is dropped.

OUTPUT
------
paper/results/heldout_rows.csv      every parsed row, with the tool's labels
paper/results/heldout_queries.csv   one line per query per policy
paper/results/heldout_run_meta.json counts, readings, network log summary
paper/heldout/labels/tasks/batch_NN.tsv   blind labelling tasks (no policy)
paper/heldout/labels/task_index.tsv       task id -> query id, row id

Labelling tasks: the union of (a) every (query, row) a policy returned and
(b) every (query, row) whose organism cell and compound name equal the query's
(the rows that decide whether "a usable row exists"), de-duplicated, ordered by
sha256 of the task id. Task id = "L" + first 16 hex of
sha256("caterva-heldout-label|" + query_id + "|" + row_id).

BRENDA data are CC BY 4.0 (Chang et al. 2021, Nucleic Acids Res. 49:D498).
"""
from __future__ import annotations

import argparse
import base64
import collections
import csv
import gzip
import hashlib
import importlib.util
import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
TESTS = ROOT / "Tests"
RESULTS = ROOT / "paper" / "results"
PAGES_DIR = HERE / "pages"
CACHE_DIR = HERE / "http_cache"
LABELS_DIR = HERE / "labels"
TASKS_DIR = LABELS_DIR / "tasks"

QUANTITIES = ("km", "kcat", "ki")
PROTOCOL_SPELLING = {"km": "Km", "kcat": "kcat", "ki": "Ki"}
PER_TABLE = 5
UNANSWERABLE_ORGANISMS = ("Homo sapiens", "Mus musculus", "Rattus norvegicus",
                          "Escherichia coli", "Saccharomyces cerevisiae")
BATCH_LINES = 150          # including the header line
LIVE_PAUSE_S = 0.5         # before every live request
TRANSPORT_RETRY_WAITS = (2.0, 5.0)
TOOL_LABELS = ("wrong_organism", "wrong_compound", "variant_mutant", "variant_isozyme",
               "altered_prep", "construct", "predicted", "flagged")

sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(ROOT))


def _load_devset():
    spec = importlib.util.spec_from_file_location(
        "caterva_run_devset", ROOT / "paper" / "benchmark" / "run_devset.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


DEV = _load_devset()   # norm, has_compound_name, row_labels, score: reused, not re-written
norm = DEV.norm


# ------------------------------------------------------------- HTTP cache ---

NET = {"live": 0, "cached": 0, "uncacheable": 0, "failed": 0, "offline_miss": 0,
       "transport_retries": 0, "http_not_definitive": 0, "not_sent_host_refuses_this_address": 0}
REFUSING_HOSTS: dict[str, dict] = {}   # host -> the refusal it gave (status, body, header)
NET_EVENTS: list[tuple] = []     # (kind, host, request) in order; sliced per query
NET_FAILURES: list[dict] = []


def _host(url: str) -> str:
    return re.sub(r"^https?://([^/]+).*$", r"\1", str(url))


def install_http_cache(offline: bool) -> None:
    for name in ("CATERVA_HTTP_RECORD", "CATERVA_HTTP_RECORDED", "CATERVA_BRENDA_RECORDED",
                 "CATERVA_RECORDED_ONLY",
                 "NCBI_API_KEY", "CORE_API_KEY", "CATERVA_ENABLE_KEGG"):
        os.environ.pop(name, None)
    import httpx
    import http_retry

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    real_get = http_retry._live_get

    # retry_get waits 1 s, 2 s, 4 s between attempts at a 429/502/503. When the
    # attempt was not sent at all (see REFUSING_HOSTS) there is nothing to wait for.
    skip_wait = {"next": False}
    real_sleep = time.sleep

    def sleep(seconds):
        if skip_wait["next"]:
            skip_wait["next"] = False
            return
        real_sleep(seconds)

    import types
    http_retry.time = types.SimpleNamespace(sleep=sleep)

    def read(path: Path, key: dict):
        record = json.loads(gzip.decompress(path.read_bytes()).decode("utf-8"))
        if record.get("key") != key:
            return None
        if "body_base64" in record:
            body = base64.b64decode(record["body_base64"], validate=True)
        else:
            body = record["body"].encode("utf-8")
        content_type = record.get("content_type")
        headers = {"content-type": content_type} if content_type else {}
        request = httpx.Request(key["method"], record.get("response_url") or key["url"])
        return httpx.Response(record["status"], headers=headers, content=body, request=request)

    def write(path: Path, key: dict, response) -> None:
        record = {"key": key, "fetched": time.strftime("%Y-%m-%d", time.gmtime()),
                  "status": response.status_code,
                  "content_type": response.headers.get("content-type"),
                  "response_url": str(response.url)}
        try:
            record["body"] = response.content.decode("utf-8")
        except UnicodeDecodeError:
            record["body_base64"] = base64.b64encode(response.content).decode("ascii")
        data = gzip.compress(json.dumps(record, sort_keys=True, indent=1).encode("utf-8"), mtime=0)
        temporary = path.with_suffix(".partial")
        temporary.write_bytes(data)
        os.replace(temporary, path)

    def cached_get(url, kwargs):
        host = _host(url)
        key = http_retry.replay_key(url, kwargs)
        path = None if key is None else CACHE_DIR / http_retry.recording_name(key)
        what = str(url) + " " + repr(kwargs.get("params"))
        if path is not None and path.is_file():
            response = read(path, key)
            if response is not None:
                NET["cached"] += 1
                NET_EVENTS.append(("cached", host, what))
                return response
        if host in REFUSING_HOSTS:
            # The host has said this network address is on its blacklist. The
            # product would send this request (four times) and get the same
            # refusal; sending hundreds more to a host that asked for none is
            # not gentle, so the refusal it gave is handed back unsent.
            refusal = REFUSING_HOSTS[host]
            NET["not_sent_host_refuses_this_address"] += 1
            NET_EVENTS.append(("http_error", host, what))
            skip_wait["next"] = True
            return httpx.Response(refusal["status"], headers={"content-type": "application/json"},
                                  content=refusal["body"].encode("utf-8"),
                                  request=httpx.Request("GET", str(url)))
        if offline:
            NET["offline_miss"] += 1
            NET_EVENTS.append(("offline_miss", host, what))
            skip_wait["next"] = True
            NET_FAILURES.append({"host": host, "url": str(url),
                                 "params": repr(kwargs.get("params")), "error": "offline: not in cache"})
            raise httpx.ConnectError("paper/heldout/run_heldout.py --offline: request not in cache")
        attempt = 0
        while True:
            time.sleep(LIVE_PAUSE_S)
            try:
                response = real_get(url, kwargs)
                break
            except httpx.TransportError as exc:
                if attempt < len(TRANSPORT_RETRY_WAITS):
                    NET["transport_retries"] += 1
                    time.sleep(TRANSPORT_RETRY_WAITS[attempt])
                    attempt += 1
                    continue
                NET["failed"] += 1
                NET_EVENTS.append(("failed", host, what))
                NET_FAILURES.append({"host": host, "url": str(url),
                                     "params": repr(kwargs.get("params")),
                                     "error": f"{type(exc).__name__}: {exc}"})
                raise
        NET["live"] += 1
        NET_EVENTS.append(("live", host, what))
        definitive = response.status_code < 500 and response.status_code != 429
        if not definitive:
            NET["http_not_definitive"] += 1
            NET_EVENTS[-1] = ("http_error", host, what)
            said = (response.headers.get("x-throttling-control") or "") + " " + response.text[:500]
            NET_FAILURES.append({"host": host, "url": str(url),
                                 "params": repr(kwargs.get("params")),
                                 "error": f"HTTP {response.status_code}: {' '.join(said.split())[:300]}"})
            if "blacklist" in said.lower():
                REFUSING_HOSTS[host] = {"status": response.status_code, "body": response.text,
                                        "said": " ".join(said.split())[:300],
                                        "at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        if path is None:
            NET["uncacheable"] += 1
        elif definitive:
            write(path, key, response)
        return response

    http_retry._live_get = cached_get


# ------------------------------------------------------------------ pages ---

def sample() -> list[dict]:
    out = []
    with open(HERE / "fetch_log.tsv", newline="") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            if row["eligible"] == "yes":
                out.append(row)
    return out


def enzyme_names() -> dict:
    idx = json.load(gzip.open(ROOT / "caterva/enzymes/data/enzyme_index.json.gz"))
    return {ec: rec.get("n", "") for ec, rec in idx["enzymes"].items()}


PAGES: dict[str, dict] = {}
ROWS: dict[tuple, list] = {}
PARSE_FAILURES: list[dict] = []
EXTRA_ROWS: dict[str, tuple] = {}   # row id -> (ec, quantity, entry): rows C carried that the
                                    # any-organism parse does not yield


def extra_row_id(ec: str, quantity: str, entry) -> str:
    for rid, (e_ec, e_q, e) in EXTRA_ROWS.items():
        if (e_ec, e_q) == (ec, quantity) and e.km_value == entry.km_value \
                and e.reference_id == entry.reference_id and e.conditions == entry.conditions \
                and e.organism == entry.organism and e.substrate == entry.substrate:
            return rid
    rid = f"{ec}:{quantity}:x{sum(1 for v in EXTRA_ROWS.values() if v[:2] == (ec, quantity))}"
    EXTRA_ROWS[rid] = (ec, quantity, entry)
    return rid


def row_of(rid: str):
    if rid in EXTRA_ROWS:
        return EXTRA_ROWS[rid][2]
    ec, q, r = rid.split(":")
    return ROWS[(ec, q)][int(r[1:])]


def load_pages() -> None:
    import brenda_client as bc
    import fallback_logic as fl

    for rec in sample():
        ec = rec["ec"]
        raw = gzip.decompress((PAGES_DIR / f"brenda_{ec}.html.gz").read_bytes())
        # as sample_enzymes.py decoded the page when it counted Km rows
        html = raw.decode("utf-8", "replace")
        try:
            raw.decode("utf-8")
            valid_utf8 = True
        except UnicodeDecodeError:
            valid_utf8 = False
        PAGES[ec] = {"html": html, "valid_utf8": valid_utf8, "sha256": hashlib.sha256(raw).hexdigest(),
                     "sha256_logged": rec["sha256"],
                     "sha256_matches_log": hashlib.sha256(raw).hexdigest() == rec["sha256"],
                     "ec_printed_on_page": ec in set(re.findall(r"\b\d+\.\d+\.\d+\.\d+\b", html)),
                     "km_rows_logged": int(rec["km_rows"])}
        for q in QUANTITIES:
            try:
                ROWS[(ec, q)] = bc.parse_brenda_km_html(
                    html, ec, target_substrates=[], target_organism=None,
                    fallback_uniprot=None, require_substrate_match=False,
                    table_label=fl.QUANTITY_TABLE_LABELS[q])
            except Exception as exc:  # noqa: BLE001 - recorded, counts against C
                ROWS[(ec, q)] = []
                PARSE_FAILURES.append({"ec": ec, "quantity": q,
                                       "error": f"{type(exc).__name__}: {exc}"})


def row_id(ec: str, quantity: str, index: int) -> str:
    return f"{ec}:{quantity}:r{index}"


# ---------------------------------------------------------------- queries ---

def query_hash(ec: str, quantity: str, organism: str, compound: str) -> str:
    text = ec + "|" + PROTOCOL_SPELLING[quantity] + "|" + organism + "|" + compound
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def organism_has_rows(rows, name: str) -> bool:
    target = norm(name)
    for e in rows:
        cell = norm(e.organism)
        if cell == target or cell.startswith(target + " "):
            return True
    return False


def enumerate_queries() -> tuple[list[dict], list[dict]]:
    queries, notes = [], []
    for ec in PAGES:
        for q in QUANTITIES:
            rows = ROWS[(ec, q)]
            pairs = sorted({(e.organism, e.substrate) for e in rows if DEV.has_compound_name(e)},
                           key=lambda p: query_hash(ec, q, p[0], p[1]))
            note = {"ec": ec, "quantity": q, "rows": len(rows),
                    "rows_without_compound_name": sum(1 for e in rows if not DEV.has_compound_name(e)),
                    "candidate_pairs": len(pairs), "answerable_queries": min(PER_TABLE, len(pairs)),
                    "unanswerable_organism": "", "unanswerable_skipped": ""}
            for rank, (organism, compound) in enumerate(pairs[:PER_TABLE], 1):
                queries.append({"query_id": f"{ec}:{q}:a{rank}", "ec": ec, "quantity": q,
                                "kind": "answerable", "hash_rank": rank,
                                "hash": query_hash(ec, q, organism, compound),
                                "organism": organism, "compound": compound,
                                "n_candidate_pairs": len(pairs)})
            if not pairs:
                note["unanswerable_skipped"] = "no candidate pair in this table"
            else:
                absent = next((o for o in UNANSWERABLE_ORGANISMS if not organism_has_rows(rows, o)), None)
                if absent is None:
                    note["unanswerable_skipped"] = "all five listed organisms have rows"
                else:
                    note["unanswerable_organism"] = absent
                    queries.append({"query_id": f"{ec}:{q}:u", "ec": ec, "quantity": q,
                                    "kind": "unanswerable", "hash_rank": "",
                                    "hash": "", "organism": absent, "compound": pairs[0][1],
                                    "n_candidate_pairs": len(pairs)})
            notes.append(note)
    return queries, notes


# --------------------------------------------------------------- policy C ---

def identify(ec: str, quantity: str, entry) -> tuple[int | None, str]:
    """Index of the carried row in the all-rows parse of the same table."""
    rows = ROWS[(ec, quantity)]

    def same(e, with_compound: bool) -> bool:
        return (e.km_value == entry.km_value and e.reference_id == entry.reference_id
                and (e.conditions or "") == (entry.conditions or "")
                and norm(e.organism) == norm(entry.organism)
                and (not with_compound or norm(e.substrate) == norm(entry.substrate)))

    for with_compound, how in ((True, "exact"), (False, "without_compound_name")):
        hits = [i for i, e in enumerate(rows) if same(e, with_compound)]
        if len(hits) == 1:
            return hits[0], how
        if len(hits) > 1:
            return hits[0], how + f"_first_of_{len(hits)}_identical"
    return None, "not_in_all_rows_parse"


def resolve(query: dict) -> dict:
    import fallback_logic as fl
    from caterva.compose.organisms import normalise_organism

    ec, quantity = query["ec"], query["quantity"]
    html = PAGES[ec]["html"]
    organism, organism_note = normalise_organism(query["organism"])
    captured: list = []
    original = fl.citation_from_brenda_entry

    def capture(entry):
        captured.append(entry)
        return original(entry)

    before = len(NET_EVENTS)
    fl.citation_from_brenda_entry = capture
    started = time.time()
    try:
        result = fl.resolve_kinetic_value(
            str(ec), str(organism), str(query["compound"]),
            html_provider=lambda ec_number, timeout=15: html,
            search_literature=False,
            quantity=quantity,
            allow_cross_species=False,
        )
    except Exception as exc:  # noqa: BLE001 - a C failure, recorded
        out = {"status": "exception", "reason": f"{type(exc).__name__}: {exc}"}
    else:
        log = [str(line) for line in (result.search_log or [])]
        verdict = [line for line in log if not line.startswith("Literature search skipped")]
        out = {"source": result.source or "", "search_log": " || ".join(log)}
        if not result.found:
            out.update(status="refused", reason=verdict[-1] if verdict else "")
        else:
            ref = getattr(result.citation, "reference_id", None)
            chosen = [e for e in captured if e.km_value == result.value
                      and e.reference_id == ref and e.conditions == result.commentary]
            if not chosen:
                out.update(status="answered_unidentified", value=result.value,
                           reason="the resolver returned a value whose row could not be identified")
            else:
                entry = chosen[-1]
                index, how = identify(ec, quantity, entry)
                out.update(status="answered", entry=entry, row_index=index, row_match=how,
                           notes=" | ".join(result.row_notes or []),
                           chosen_because=result.chosen_because or "",
                           cross_species=bool(getattr(result, "cross_species_flag", False)))
    finally:
        fl.citation_from_brenda_entry = original
    events = NET_EVENTS[before:]
    out["seconds"] = round(time.time() - started, 2)
    out["organism_sent"] = organism
    out["organism_note"] = organism_note or ""
    out["net"] = collections.Counter(kind for kind, _, _ in events)
    out["hosts"] = ";".join(sorted({host for _, host, _ in events}))
    # A request retry_get repeated counts as failed only if its last attempt failed.
    last = {what: (kind, host) for kind, host, what in events}
    out["hosts_failed"] = ";".join(sorted({host for kind, host in last.values()
                                           if kind in ("failed", "offline_miss", "http_error")}))
    return out


# ----------------------------------------------------------------- output ---

def clean(text) -> str:
    return " ".join(str(text if text is not None else "").split())


def value_text(entry) -> str:
    if getattr(entry, "value_range", None):
        low, high = entry.value_range
        return f"{low!r}-{high!r}"
    return repr(float(entry.km_value))


QUERY_FIELDS = [
    "query_id", "ec", "enzyme_name", "quantity", "kind", "hash_rank", "query_organism",
    "query_compound", "n_candidate_pairs", "n_rows_exact_organism_compound", "policy", "status",
    "row_id", "table", "row_index", "row_organism", "row_compound", "row_value", "row_unit",
    "row_commentary", "row_reference",
    *[f"tool_{name}" for name in TOOL_LABELS], "tool_row_class",
    "c_source", "c_refusal_reason", "c_chosen_because", "c_row_notes", "c_row_match",
    "c_cross_species", "c_organism_sent", "c_search_log", "c_seconds",
    "c_requests_live", "c_requests_cached", "c_requests_failed", "c_hosts", "c_hosts_failed",
]


def policy_line(base: dict, policy: str, status: str, ec: str, quantity: str,
                index, entry, query: dict) -> dict:
    import fallback_logic as fl

    line = dict(base, policy=policy, status=status)
    for name in QUERY_FIELDS:
        line.setdefault(name, "")
    if entry is not None:
        labels = DEV.score(entry, quantity, query["organism"], query["compound"])
        line.update(
            row_id="" if index is None else row_id(ec, quantity, index),
            table=fl.QUANTITY_TABLE_LABELS[quantity],
            row_index="" if index is None else index,
            row_organism=clean(entry.organism), row_compound=clean(entry.substrate),
            row_value=value_text(entry), row_unit=entry.unit,
            row_commentary=clean(entry.conditions), row_reference=entry.reference_id or "",
            tool_row_class=labels["row_class"],
            **{f"tool_{name}": int(bool(labels[name])) for name in TOOL_LABELS})
    return line


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true",
                    help="answer every request from paper/heldout/http_cache/; a miss is refused")
    ap.add_argument("--out", default="",
                    help="write results/ and labels/ under this directory instead (to compare runs)")
    ap.add_argument("--limit-ec", type=int, default=0, help="first N EC numbers only (smoke test; writes nothing)")
    args = ap.parse_args()
    global RESULTS, LABELS_DIR, TASKS_DIR
    if args.out:
        RESULTS = Path(args.out) / "results"
        LABELS_DIR = Path(args.out) / "labels"
        TASKS_DIR = LABELS_DIR / "tasks"
    started = time.time()
    install_http_cache(args.offline)
    import fallback_logic as fl

    load_pages()
    names = enzyme_names()
    if args.limit_ec:
        keep = list(PAGES)[:args.limit_ec]
        for ec in list(PAGES):
            if ec not in keep:
                del PAGES[ec]
    queries, table_notes = enumerate_queries()
    print(f"{len(PAGES)} pages, {len(queries)} queries, {len(PARSE_FAILURES)} parse failures", flush=True)

    lines: list[dict] = []
    pairs: dict[tuple, None] = {}       # (query_id, row_id) -> None, insertion-ordered
    unmapped: list[dict] = []
    organism_rewrites: list[dict] = []
    for n, query in enumerate(queries, 1):
        ec, q = query["ec"], query["quantity"]
        rows = ROWS[(ec, q)]
        named = [(i, e) for i, e in enumerate(rows) if DEV.has_compound_name(e)]
        exact = [(i, e) for i, e in named if norm(e.organism) == norm(query["organism"])
                 and norm(e.substrate) == norm(query["compound"])]
        base = {"query_id": query["query_id"], "ec": ec, "enzyme_name": names.get(ec, ""),
                "quantity": q, "kind": query["kind"], "hash_rank": query["hash_rank"],
                "query_organism": query["organism"], "query_compound": query["compound"],
                "n_candidate_pairs": query["n_candidate_pairs"],
                "n_rows_exact_organism_compound": len(exact)}
        for i, _ in exact:
            pairs[(query["query_id"], row_id(ec, q, i))] = None

        b1 = next(((i, e) for i, e in named if norm(query["compound"]) in norm(e.substrate)), None)
        b2 = exact[0] if exact else None
        for policy, hit in (("B1", b1), ("B2", b2)):
            if hit is None:
                lines.append(policy_line(base, policy, "refused", ec, q, None, None, query))
            else:
                lines.append(policy_line(base, policy, "answered", ec, q, hit[0], hit[1], query))
                pairs[(query["query_id"], row_id(ec, q, hit[0]))] = None

        c = resolve(query)
        entry = c.get("entry")
        line = policy_line(base, "C", c["status"], ec, q, c.get("row_index"), entry, query)
        line.update(
            c_source=c.get("source", ""),
            c_refusal_reason=clean(c.get("reason", "")),
            c_chosen_because=clean(c.get("chosen_because", "")),
            c_row_notes=clean(c.get("notes", "")),
            c_row_match=c.get("row_match", ""),
            c_cross_species="" if entry is None else int(c.get("cross_species", False)),
            c_organism_sent=c["organism_sent"],
            c_search_log=clean(c.get("search_log", "")),
            c_seconds=c["seconds"],
            c_requests_live=c["net"].get("live", 0), c_requests_cached=c["net"].get("cached", 0),
            c_requests_failed=sum(c["net"].get(k, 0) for k in ("failed", "offline_miss", "http_error")),
            c_hosts=c["hosts"], c_hosts_failed=c["hosts_failed"])
        lines.append(line)
        if entry is not None:
            if c.get("row_index") is None:
                rid = extra_row_id(ec, q, entry)
                line["row_id"] = rid
                pairs[(query["query_id"], rid)] = None
                unmapped.append({"query_id": query["query_id"], "row_id": rid,
                                 "organism": entry.organism,
                                 "compound": entry.substrate, "value": value_text(entry),
                                 "commentary": entry.conditions, "reference": entry.reference_id})
            else:
                pairs[(query["query_id"], row_id(ec, q, c["row_index"]))] = None
        if c["organism_sent"] != query["organism"]:
            organism_rewrites.append({"query_id": query["query_id"], "asked": query["organism"],
                                      "sent": c["organism_sent"], "note": c["organism_note"]})
        print(f"[{n}/{len(queries)}] {query['query_id']} C={c['status']} {c['seconds']}s "
              f"live={c['net'].get('live', 0)} cached={c['net'].get('cached', 0)} "
              f"failed={sum(c['net'].get(k, 0) for k in ('failed', 'offline_miss', 'http_error'))}", flush=True)

    # ------------------------------------------------------------ counts ---
    counts = {
        "queries_by_quantity_and_kind": {
            q: dict(collections.Counter(x["kind"] for x in queries if x["quantity"] == q))
            for q in QUANTITIES},
        "status_by_policy": {
            p: dict(sorted(collections.Counter(x["status"] for x in lines if x["policy"] == p).items()))
            for p in ("B1", "B2", "C")},
        "status_by_policy_quantity_kind": {
            p: {f"{q}/{k}": dict(sorted(collections.Counter(
                x["status"] for x in lines
                if x["policy"] == p and x["quantity"] == q and x["kind"] == k).items()))
                for q in QUANTITIES for k in ("answerable", "unanswerable")}
            for p in ("B1", "B2", "C")},
        "c_refusal_sources": dict(sorted(collections.Counter(
            x["c_source"] for x in lines if x["policy"] == "C" and x["status"] == "refused").items())),
        "c_row_match": dict(sorted(collections.Counter(
            x["c_row_match"] for x in lines if x["policy"] == "C" and x["status"] == "answered").items())),
    }
    print(json.dumps(counts, indent=1))
    print(json.dumps(NET), f"{len(NET_FAILURES)} failed requests; {time.time() - started:.0f} s")
    print(json.dumps(collections.Counter(f"{f['host']} {f['error'][:60]}" for f in NET_FAILURES), indent=1))
    if args.limit_ec:
        return 0

    # ------------------------------------------------------------- files ---
    RESULTS.mkdir(parents=True, exist_ok=True)
    with open(RESULTS / "heldout_queries.csv", "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=QUERY_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(lines)

    row_fields = ["row_id", "ec", "enzyme_name", "quantity", "table", "row_index", "organism",
                  "compound", "in_any_organism_parse", "has_compound_name", "value", "unit", "commentary", "reference",
                  "uniprot", "tool_flagged", "tool_flag_reason", "tool_predicted",
                  "tool_variant_mutant", "tool_variant_isozyme", "tool_altered_prep",
                  "tool_construct", "tool_variant_status", "tool_preparation_status",
                  "tool_row_class"]
    with open(RESULTS / "heldout_rows.csv", "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=row_fields, lineterminator="\n")
        writer.writeheader()
        every = [(row_id(ec, q, i), ec, q, i, e) for (ec, q), rows in ROWS.items()
                 if ec in PAGES for i, e in enumerate(rows)]
        every += [(rid, ec, q, "", e) for rid, (ec, q, e) in EXTRA_ROWS.items()]
        for rid, ec, q, i, e in every:
            labels = DEV.row_labels(e, q)
            writer.writerow({
                "row_id": rid, "ec": ec, "enzyme_name": names.get(ec, ""),
                "quantity": q, "table": fl.QUANTITY_TABLE_LABELS[q], "row_index": i,
                "organism": clean(e.organism), "compound": clean(e.substrate),
                "in_any_organism_parse": int(i != ""),
                "has_compound_name": int(DEV.has_compound_name(e)),
                "value": value_text(e), "unit": e.unit, "commentary": clean(e.conditions),
                "reference": e.reference_id or "", "uniprot": e.uniprot or "",
                "tool_flagged": int(labels["flagged"]), "tool_flag_reason": clean(e.flag_reason),
                "tool_predicted": int(labels["predicted"]),
                "tool_variant_mutant": int(labels["variant_mutant"]),
                "tool_variant_isozyme": int(labels["variant_isozyme"]),
                "tool_altered_prep": int(labels["altered_prep"]),
                "tool_construct": int(labels["construct"]),
                "tool_variant_status": labels["variant_status"],
                "tool_preparation_status": labels["preparation_status"],
                "tool_row_class": labels["row_class"]})

    # labelling tasks: no policy information
    by_query = {x["query_id"]: x for x in queries}
    tasks = []
    for query_id, rid in pairs:
        ec, q, _ = rid.split(":")
        e = row_of(rid)
        task_id = "L" + hashlib.sha256(
            ("caterva-heldout-label|" + query_id + "|" + rid).encode("utf-8")).hexdigest()[:16]
        query = by_query[query_id]
        tasks.append({"id": task_id, "ec": ec, "enzyme_name": names.get(ec, ""),
                      "quantity": PROTOCOL_SPELLING[q],
                      "query_organism": query["organism"], "query_compound": query["compound"],
                      "row_organism": clean(e.organism), "row_compound": clean(e.substrate),
                      "row_value": f"{value_text(e)} {e.unit}".strip(),
                      "row_commentary": clean(e.conditions),
                      "_query_id": query_id, "_row_id": rid})
    assert len({t["id"] for t in tasks}) == len(tasks), "task id collision"
    tasks.sort(key=lambda t: hashlib.sha256(t["id"].encode("utf-8")).hexdigest())
    task_fields = ["id", "ec", "enzyme_name", "quantity", "query_organism", "query_compound",
                   "row_organism", "row_compound", "row_value", "row_commentary"]
    TASKS_DIR.mkdir(parents=True, exist_ok=True)
    for old in TASKS_DIR.glob("batch_*.tsv"):
        old.unlink()
    per_file = BATCH_LINES - 1
    batch_files = []
    for b in range(0, len(tasks), per_file):
        path = TASKS_DIR / f"batch_{b // per_file + 1:02d}.tsv"
        with open(path, "w", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=task_fields, delimiter="\t",
                                    lineterminator="\n", extrasaction="ignore",
                                    quoting=csv.QUOTE_NONE, escapechar="\\")
            writer.writeheader()
            writer.writerows(tasks[b:b + per_file])
        batch_files.append(str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path))
    with open(LABELS_DIR / "task_index.tsv", "w", newline="") as fh:
        fh.write("id\tquery_id\trow_id\n")
        for t in tasks:
            fh.write(f"{t['id']}\t{t['_query_id']}\t{t['_row_id']}\n")

    meta = {
        "pages": len(PAGES), "queries": len(queries),
        "offline": bool(args.offline),
        "counts": counts,
        "label_tasks": len(tasks), "label_batch_files": batch_files,
        "tables": table_notes,
        "parse_failures": PARSE_FAILURES,
        "pages_sha256_mismatch": [ec for ec, p in PAGES.items() if not p["sha256_matches_log"]],
        "pages_with_bytes_that_are_not_utf8": [ec for ec, p in PAGES.items() if not p["valid_utf8"]],
        "pages_not_printing_their_ec": [ec for ec, p in PAGES.items() if not p["ec_printed_on_page"]],
        "km_rows_differ_from_fetch_log": [
            {"ec": ec, "logged": p["km_rows_logged"], "parsed_now": len(ROWS[(ec, "km")])}
            for ec, p in PAGES.items() if p["km_rows_logged"] != len(ROWS[(ec, "km")])],
        "c_answers_not_mapped_to_a_parsed_row": unmapped,
        "organism_rewritten_by_normalise_organism": organism_rewrites,
        "network": dict(NET),
        "hosts_that_refused_this_network_address": {
            h: {k: v for k, v in r.items() if k != "body"} for h, r in REFUSING_HOSTS.items()},
        "queries_with_a_failed_request_by_host": dict(sorted(collections.Counter(
            h for x in lines if x["policy"] == "C" for h in str(x["c_hosts_failed"]).split(";") if h).items())),
        "network_failures": NET_FAILURES,
        "hosts_asked": dict(sorted(collections.Counter(host for _, host, _ in NET_EVENTS).items())),
        "http_cache_files": len(list(CACHE_DIR.glob("*.json.gz"))),
        "runtime_seconds": round(time.time() - started),
    }
    (RESULTS / "heldout_run_meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n")
    print(f"label tasks {len(tasks)} in {len(batch_files)} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
