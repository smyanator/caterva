#!/usr/bin/env python3
"""Supplementary held-out set: the page-rule queries that were never asked.

    .venv/bin/python paper/heldout/run_supplement.py            # live on a cache miss
    .venv/bin/python paper/heldout/run_supplement.py --offline  # cache only, no socket

Written on 2026-12-24 (UTC), AFTER the held-out results were seen, in answer to
check 2 of paper/heldout/AUDIT.md (DEVIATIONS.md, entry 3). The main run
(run_heldout.py) took its candidate (organism, compound) pairs from the rows
Caterva's parser yields; PROTOCOL.md takes them from the page. The queries the
page rule gives and the main run did not ask are run here, with all three
policies, and are reported BESIDE the main results, never merged into them.
Nothing of the main run is rewritten: this script writes only the files named
under OUTPUT. It computes NO score and assigns NO label.

QUERIES
-------
paper/heldout/enumerate_page_queries.py (page read with page_reader.py, which
imports nothing from Caterva): per table, the first five (organism, compound)
pairs of the valued page rows by the protocol's hash, and the protocol's
unanswerable query. A page-rule query is supplementary when the main run asked
no query with the same kind, organism and compound in that table. Ids:
"<ec>:<quantity>:s<page rank>" (answerable) and "<ec>:<quantity>:su"
(unanswerable).

ROWS
----
The parser does not yield the rows these queries are about, so B1 and B2 work
on the PAGE rows of page_reader.py, in page order. A page row is written
"<ec>:<quantity>:p<index>" (index among the page rows of that table, 0-based).
Only a row with a value (a number or a range) can be returned; a row whose
value cell reads "additional information" has nothing to return.

POLICIES
--------
B1  first valued page row, in page order, whose compound cell contains the
    query compound as a substring; any organism.
B2  first valued page row whose organism cell equals the query organism and
    whose compound cell equals the query compound.
    (Both case-insensitive and whitespace-normalised: run_heldout's `norm`.)
C   run_heldout.resolve(query): the same function, the same patches, the same
    arguments as the main run (resolve_kinetic_value with the stored page,
    quantity, allow_cross_species=False, search_literature=False), through the
    same disk cache (paper/heldout/http_cache/). The row C carried is then
    looked up among the page rows (number, first reference id, organism,
    compound and commentary, ignoring white space); a carried row found on no
    page row gets the id "<ec>:<quantity>:cx<n>" and a labelling task.

    PubChem: in the main run the host refused the first request ("On the
    blacklist", HTTP 503) and the harness sent it no other. The same host
    refuses this network, so here NO request is sent to it at all: the refusal
    recorded in paper/results/heldout_run_meta.json is handed back for every
    PubChem request that is not in the cache, exactly as the main run handed
    it back after its first request. C therefore runs under the same PubChem
    outage as the main run.

TOOL LABELS
-----------
For a B1/B2 row, Caterva's row classifiers (run_devset.score, as in the main
run) are applied to the parser's own entry for that page row. When the main
run's any-organism parse yields the row with the page's organism and compound
cells, that entry is used. Otherwise the table is parsed for the row's
organism (parse_brenda_km_html with target_organism=<the row's organism cell>:
the parser accepts an organism cell it is asked for, including the ones its
any-organism pattern rejects). If the parser yields no such entry even then,
an entry is built from the page cells. `tool_entry_source` in
heldout_supplement_rows.csv says which. For a C row the labels are of the
entry C carried. What B1 and B2 return, and what a labelling task shows, is
always the page's cells, never the parser's.

OUTPUT
------
paper/results/heldout_supplement_queries.csv  one line per query per policy
                                              (the columns of heldout_queries.csv)
paper/results/heldout_supplement_rows.csv     every page row of every table that
                                              has a supplementary query
paper/results/heldout_supplement_meta.json    counts, network summary
paper/heldout/labels/supplement_tasks/batch_NN.tsv   blind labelling tasks
paper/heldout/labels/supplement_task_index.tsv       task id -> query id, row id

Labelling tasks: as in the main run, the union of every (query, row) a policy
returned and every (query, row) whose organism and compound cells equal the
query's; the same ten columns, the same task-id rule ("L" + first 16 hex of
sha256("caterva-heldout-label|" + query_id + "|" + row_id)), ordered by sha256
of the task id, at most 149 tasks per file.

BRENDA data are CC BY 4.0 (Chang et al. 2021, Nucleic Acids Res. 49:D498).
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import importlib.util
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RESULTS = ROOT / "paper" / "results"
LABELS_DIR = HERE / "labels"
TASKS_DIR = LABELS_DIR / "supplement_tasks"
PUBCHEM = "pubchem.ncbi.nlm.nih.gov"
_IPV4 = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


H = _load("caterva_run_heldout", HERE / "run_heldout.py")        # the main run's code, unchanged
E = _load("caterva_enumerate_page_queries", HERE / "enumerate_page_queries.py")
pr = E.pr
norm = H.norm


def page_value_text(row: dict) -> str:
    """As run_heldout.value_text writes a parsed row's value."""
    span = pr.value_range(row)
    if span:
        return f"{span[0]!r}-{span[1]!r}"
    return repr(float(row["value_text"]))


def same_row(entry, row: dict, with_compound: bool = True, with_commentary: bool = True) -> bool:
    return (row["has_value"] and entry.km_value == pr.value_number(row)
            and E.first_reference(entry.reference_id) == E.first_reference(row["reference"])
            and E.nospace(entry.organism) == E.nospace(row["organism"])
            and (not with_commentary or E.nospace(entry.conditions) == E.nospace(row["commentary"]))
            and (not with_compound or E.nospace(entry.substrate) == E.nospace(row["compound"])))


_ORGANISM_PARSE: dict[tuple, list] = {}


def tool_entry(ec: str, quantity: str, row: dict):
    """(entry, source) for a valued page row; see TOOL LABELS."""
    import brenda_client as bc
    import fallback_logic as fl

    if row["parser_row_id"] and not ({"organism_cell_misread", "compound_cell_misread"} & set(row["misread"])):
        return H.row_of(row["parser_row_id"]), "parser_entry_any_organism_parse"
    key = (ec, quantity, row["organism"])
    if key not in _ORGANISM_PARSE:
        try:
            _ORGANISM_PARSE[key] = bc.parse_brenda_km_html(
                H.PAGES[ec]["html"], ec, target_substrates=[], target_organism=row["organism"],
                fallback_uniprot=None, require_substrate_match=False,
                table_label=fl.QUANTITY_TABLE_LABELS[quantity])
        except Exception:  # noqa: BLE001 - falls through to the page cells, and is said
            _ORGANISM_PARSE[key] = []
    for with_compound, how in ((True, "parser_entry_for_the_rows_organism"),
                               (False, "parser_entry_for_the_rows_organism_compound_cell_differs")):
        for entry in _ORGANISM_PARSE[key]:
            if same_row(entry, row, with_compound=with_compound):
                return entry, how
    span = pr.value_range(row)
    entry = bc.BRENDAKmEntry(
        km_value=pr.value_number(row), value_range=span, unit=pr.UNITS[quantity],
        substrate=row["compound"], organism=row["organism"],
        conditions=row["commentary"] or None,
        reference_id=E.first_reference(row["reference"]) or None)
    return entry, "built_from_page_cells_parser_yields_no_entry"


def find_page_row(rows: list[dict], entry) -> tuple[int | None, str]:
    """Index of the page row C carried."""
    for with_compound, with_commentary, how in (
            (True, True, "exact"), (False, True, "without_compound_cell"),
            (True, False, "without_commentary_cell")):
        hits = [r["index"] for r in rows if same_row(entry, r, with_compound, with_commentary)]
        if len(hits) == 1:
            return hits[0], how
        if len(hits) > 1:
            return hits[0], how + f"_first_of_{len(hits)}_identical"
    return None, "not_on_a_page_row"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true",
                    help="answer every request from paper/heldout/http_cache/; a miss is refused")
    ap.add_argument("--out", default="",
                    help="write results/ and labels/ under this directory instead (to compare runs)")
    args = ap.parse_args()
    global RESULTS, LABELS_DIR, TASKS_DIR
    if args.out:
        RESULTS = Path(args.out) / "results"
        LABELS_DIR = Path(args.out) / "labels"
        TASKS_DIR = LABELS_DIR / "supplement_tasks"
    started = time.time()

    main_meta = json.loads((ROOT / "paper" / "results" / "heldout_run_meta.json").read_text())
    refusal = main_meta["hosts_that_refused_this_network_address"][PUBCHEM]
    H.install_http_cache(args.offline)
    # The refusal the main run recorded, handed back unsent (see POLICIES, C).
    # The meta keeps what the host said, not the raw body; the body handed
    # back is the JSON part of what it said.
    body = refusal["said"][refusal["said"].index("{"):]
    H.REFUSING_HOSTS[PUBCHEM] = {"status": refusal["status"], "body": body,
                                 "said": refusal["said"], "at_utc": refusal["at_utc"]}
    import fallback_logic as fl

    H.load_pages()
    names = H.enzyme_names()
    data = E.compute()
    comparison = E.compare(data)
    queries = []
    for x in comparison["page_queries"]:
        if x["asked_as"]:
            continue
        ec, q = x["ec"], x["quantity"]
        query_id = f"{ec}:{q}:s{x['page_rank']}" if x["kind"] == "answerable" else f"{ec}:{q}:su"
        queries.append({"query_id": query_id, "ec": ec, "quantity": q, "kind": x["kind"],
                        "hash_rank": x["page_rank"], "hash": x["hash"],
                        "organism": x["organism"], "compound": x["compound"],
                        "n_candidate_pairs": x["n_page_pairs"]})
    print(f"{len(queries)} supplementary queries "
          f"({sum(q['kind'] == 'answerable' for q in queries)} answerable, "
          f"{sum(q['kind'] == 'unanswerable' for q in queries)} unanswerable)", flush=True)

    lines: list[dict] = []
    pairs: dict[tuple, None] = {}
    extra: dict[str, tuple] = {}            # "<ec>:<q>:cx<n>" -> (ec, q, entry)
    task_rows: dict[str, dict] = {}         # row id -> what a task shows
    entry_source: dict[str, str] = {}
    organism_rewrites = []

    def show(rid: str, ec: str, q: str, row: dict) -> None:
        task_rows[rid] = {"row_organism": pr.squash(row["organism"]),
                          "row_compound": pr.squash(row["compound"]),
                          "row_value": f"{page_value_text(row)} {pr.UNITS[q]}".strip(),
                          "row_commentary": pr.squash(row["commentary"])}

    def fill(line: dict, ec: str, q: str, rid: str, row: dict | None, entry, query: dict) -> None:
        labels = H.DEV.score(entry, q, query["organism"], query["compound"])
        line.update(
            row_id=rid, table=fl.QUANTITY_TABLE_LABELS[q],
            row_index="" if row is None else row["index"],
            row_organism=pr.squash(row["organism"]) if row else H.clean(entry.organism),
            row_compound=pr.squash(row["compound"]) if row else H.clean(entry.substrate),
            row_value=page_value_text(row) if row else H.value_text(entry),
            row_unit=pr.UNITS[q],
            row_commentary=pr.squash(row["commentary"]) if row else H.clean(entry.conditions),
            row_reference=(E.first_reference(row["reference"]) if row else entry.reference_id) or "",
            tool_row_class=labels["row_class"],
            **{f"tool_{name}": int(bool(labels[name])) for name in H.TOOL_LABELS})

    for n, query in enumerate(queries, 1):
        ec, q = query["ec"], query["quantity"]
        rows = data["tables"][(ec, q)]["rows"]
        valued = [r for r in rows if r["has_value"]]
        exact = [r for r in valued if norm(r["organism"]) == norm(query["organism"])
                 and norm(r["compound"]) == norm(query["compound"])]
        base = {"query_id": query["query_id"], "ec": ec, "enzyme_name": names.get(ec, ""),
                "quantity": q, "kind": query["kind"], "hash_rank": query["hash_rank"],
                "query_organism": query["organism"], "query_compound": query["compound"],
                "n_candidate_pairs": query["n_candidate_pairs"],
                "n_rows_exact_organism_compound": len(exact)}
        for r in exact:
            rid = f"{ec}:{q}:p{r['index']}"
            pairs[(query["query_id"], rid)] = None
            show(rid, ec, q, r)

        b1 = next((r for r in valued if norm(query["compound"]) in norm(r["compound"])), None)
        b2 = exact[0] if exact else None
        for policy, hit in (("B1", b1), ("B2", b2)):
            line = H.policy_line(base, policy, "refused" if hit is None else "answered",
                                 ec, q, None, None, query)
            if hit is not None:
                rid = f"{ec}:{q}:p{hit['index']}"
                entry, source = tool_entry(ec, q, hit)
                entry_source[rid] = source
                fill(line, ec, q, rid, hit, entry, query)
                pairs[(query["query_id"], rid)] = None
                show(rid, ec, q, hit)
            lines.append(line)

        c = H.resolve(query)
        entry = c.get("entry")
        line = H.policy_line(base, "C", c["status"], ec, q, None, None, query)
        row_match = ""
        if entry is not None:
            index, row_match = find_page_row(rows, entry)
            if index is None:
                rid = next((k for k, (e_ec, e_q, e) in extra.items()
                            if (e_ec, e_q) == (ec, q) and e == entry), None)
                if rid is None:
                    rid = f"{ec}:{q}:cx{sum(1 for v in extra.values() if v[:2] == (ec, q))}"
                    extra[rid] = (ec, q, entry)
                fill(line, ec, q, rid, None, entry, query)
                task_rows[rid] = {"row_organism": H.clean(entry.organism),
                                  "row_compound": H.clean(entry.substrate),
                                  "row_value": f"{H.value_text(entry)} {entry.unit}".strip(),
                                  "row_commentary": H.clean(entry.conditions)}
            else:
                rid = f"{ec}:{q}:p{index}"
                fill(line, ec, q, rid, rows[index], entry, query)
                show(rid, ec, q, rows[index])
            pairs[(query["query_id"], rid)] = None
        line.update(
            c_source=c.get("source", ""),
            c_refusal_reason=H.clean(c.get("reason", "")),
            c_chosen_because=H.clean(c.get("chosen_because", "")),
            c_row_notes=H.clean(c.get("notes", "")),
            c_row_match=row_match,
            c_cross_species="" if entry is None else int(c.get("cross_species", False)),
            c_organism_sent=c["organism_sent"],
            c_search_log=H.clean(c.get("search_log", "")),
            c_seconds=c["seconds"],
            c_requests_live=c["net"].get("live", 0), c_requests_cached=c["net"].get("cached", 0),
            c_requests_failed=sum(c["net"].get(k, 0) for k in ("failed", "offline_miss", "http_error")),
            c_hosts=c["hosts"], c_hosts_failed=c["hosts_failed"])
        lines.append(line)
        if c["organism_sent"] != query["organism"]:
            organism_rewrites.append({"query_id": query["query_id"], "asked": query["organism"],
                                      "sent": c["organism_sent"], "note": c["organism_note"]})
        print(f"[{n}/{len(queries)}] {query['query_id']} B1={lines[-3]['status']} B2={lines[-2]['status']} "
              f"C={c['status']} {c['seconds']}s live={c['net'].get('live', 0)} "
              f"cached={c['net'].get('cached', 0)} "
              f"failed={sum(c['net'].get(k, 0) for k in ('failed', 'offline_miss', 'http_error'))}",
              flush=True)

    counts = {
        "queries_by_quantity_and_kind": {
            q: dict(collections.Counter(x["kind"] for x in queries if x["quantity"] == q))
            for q in H.QUANTITIES},
        "status_by_policy": {
            p: dict(sorted(collections.Counter(x["status"] for x in lines if x["policy"] == p).items()))
            for p in ("B1", "B2", "C")},
        "status_by_policy_and_kind": {
            p: {k: dict(sorted(collections.Counter(
                x["status"] for x in lines if x["policy"] == p and x["kind"] == k).items()))
                for k in ("answerable", "unanswerable")}
            for p in ("B1", "B2", "C")},
        "c_refusal_sources": dict(sorted(collections.Counter(
            x["c_source"] for x in lines if x["policy"] == "C" and x["status"] == "refused").items())),
        "c_row_match": dict(sorted(collections.Counter(
            x["c_row_match"] for x in lines if x["policy"] == "C" and x["status"] == "answered").items())),
        "b1_b2_tool_entry_source": dict(sorted(collections.Counter(entry_source.values()).items())),
    }
    print(json.dumps(counts, indent=1))
    print(json.dumps(H.NET), f"{len(H.NET_FAILURES)} failed requests; {time.time() - started:.0f} s")

    RESULTS.mkdir(parents=True, exist_ok=True)
    with open(RESULTS / "heldout_supplement_queries.csv", "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=H.QUERY_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(lines)

    row_fields = ["row_id", "ec", "enzyme_name", "quantity", "table", "row_index", "organism",
                  "compound", "value_kind", "has_value", "value", "unit", "commentary", "reference",
                  "uniprot", "parser_row_id", "parser_organism", "parser_compound", "parser_misread",
                  "tool_entry_source", "tool_flagged", "tool_flag_reason", "tool_predicted",
                  "tool_variant_mutant", "tool_variant_isozyme", "tool_altered_prep",
                  "tool_construct", "tool_variant_status", "tool_preparation_status",
                  "tool_row_class"]
    tables = sorted({(x["ec"], x["quantity"]) for x in queries},
                    key=lambda t: [(x["ec"], x["quantity"]) for x in queries].index(t))
    with open(RESULTS / "heldout_supplement_rows.csv", "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=row_fields, lineterminator="\n")
        writer.writeheader()
        for ec, q in tables:
            for r in data["tables"][(ec, q)]["rows"]:
                rid = f"{ec}:{q}:p{r['index']}"
                out = {"row_id": rid, "ec": ec, "enzyme_name": names.get(ec, ""), "quantity": q,
                       "table": fl.QUANTITY_TABLE_LABELS[q], "row_index": r["index"],
                       "organism": r["organism"], "compound": r["compound"],
                       "value_kind": r["value_kind"], "has_value": int(r["has_value"]),
                       "value": page_value_text(r) if r["has_value"] else r["value_text"],
                       "unit": pr.UNITS[q], "commentary": r["commentary"],
                       "reference": r["reference"], "uniprot": r["uniprot"],
                       "parser_row_id": r["parser_row_id"], "parser_organism": r["parser_organism"],
                       "parser_compound": r["parser_compound"],
                       "parser_misread": "+".join(k for k in r["misread"] if k != "commentary_cell_differs")}
                if r["has_value"]:
                    entry, source = tool_entry(ec, q, r)
                    labels = H.DEV.row_labels(entry, q)
                    out.update({
                        "tool_entry_source": source,
                        "tool_flagged": int(labels["flagged"]), "tool_flag_reason": H.clean(entry.flag_reason),
                        "tool_predicted": int(labels["predicted"]),
                        "tool_variant_mutant": int(labels["variant_mutant"]),
                        "tool_variant_isozyme": int(labels["variant_isozyme"]),
                        "tool_altered_prep": int(labels["altered_prep"]),
                        "tool_construct": int(labels["construct"]),
                        "tool_variant_status": labels["variant_status"],
                        "tool_preparation_status": labels["preparation_status"],
                        "tool_row_class": labels["row_class"]})
                writer.writerow(out)
        for rid, (ec, q, entry) in extra.items():
            labels = H.DEV.row_labels(entry, q)
            writer.writerow({
                "row_id": rid, "ec": ec, "enzyme_name": names.get(ec, ""), "quantity": q,
                "table": fl.QUANTITY_TABLE_LABELS[q], "row_index": "",
                "organism": H.clean(entry.organism), "compound": H.clean(entry.substrate),
                "value_kind": "", "has_value": 1, "value": H.value_text(entry), "unit": entry.unit,
                "commentary": H.clean(entry.conditions), "reference": entry.reference_id or "",
                "uniprot": entry.uniprot or "", "tool_entry_source": "entry_carried_by_C_not_on_a_page_row",
                "tool_flagged": int(labels["flagged"]), "tool_flag_reason": H.clean(entry.flag_reason),
                "tool_predicted": int(labels["predicted"]),
                "tool_variant_mutant": int(labels["variant_mutant"]),
                "tool_variant_isozyme": int(labels["variant_isozyme"]),
                "tool_altered_prep": int(labels["altered_prep"]),
                "tool_construct": int(labels["construct"]),
                "tool_variant_status": labels["variant_status"],
                "tool_preparation_status": labels["preparation_status"],
                "tool_row_class": labels["row_class"]})

    by_query = {x["query_id"]: x for x in queries}
    tasks = []
    for query_id, rid in pairs:
        ec, q, _ = rid.split(":")
        query = by_query[query_id]
        task_id = "L" + hashlib.sha256(
            ("caterva-heldout-label|" + query_id + "|" + rid).encode("utf-8")).hexdigest()[:16]
        tasks.append(dict(task_rows[rid], id=task_id, ec=ec, enzyme_name=names.get(ec, ""),
                          quantity=H.PROTOCOL_SPELLING[q], query_organism=query["organism"],
                          query_compound=query["compound"], _query_id=query_id, _row_id=rid))
    assert len({t["id"] for t in tasks}) == len(tasks), "task id collision"
    with open(ROOT / "paper" / "heldout" / "labels" / "task_index.tsv", newline="") as fh:
        main_ids = {r["id"] for r in csv.DictReader(fh, delimiter="\t")}
    assert not main_ids & {t["id"] for t in tasks}, "task id shared with the main run"
    tasks.sort(key=lambda t: hashlib.sha256(t["id"].encode("utf-8")).hexdigest())
    task_fields = ["id", "ec", "enzyme_name", "quantity", "query_organism", "query_compound",
                   "row_organism", "row_compound", "row_value", "row_commentary"]
    TASKS_DIR.mkdir(parents=True, exist_ok=True)
    for old in TASKS_DIR.glob("batch_*.tsv"):
        old.unlink()
    per_file = H.BATCH_LINES - 1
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
    with open(LABELS_DIR / "supplement_task_index.tsv", "w", newline="") as fh:
        fh.write("id\tquery_id\trow_id\n")
        for t in tasks:
            fh.write(f"{t['id']}\t{t['_query_id']}\t{t['_row_id']}\n")

    meta = {
        "written": "2026-12-24 (UTC), after the held-out results were seen; "
                   "see paper/heldout/DEVIATIONS.md, entry 3",
        "script": "paper/heldout/run_supplement.py",
        "queries": len(queries),
        "queries_answerable": sum(x["kind"] == "answerable" for x in queries),
        "queries_unanswerable": sum(x["kind"] == "unanswerable" for x in queries),
        "query_list": [{k: x[k] for k in ("query_id", "kind", "organism", "compound")} for x in queries],
        "offline": bool(args.offline),
        "counts": counts,
        "label_tasks": len(tasks), "label_batch_files": batch_files,
        "c_answers_not_on_a_page_row": [
            {"row_id": rid, "organism": e.organism, "compound": e.substrate,
             "value": H.value_text(e), "commentary": e.conditions, "reference": e.reference_id}
            for rid, (_, _, e) in extra.items()],
        "organism_rewritten_by_normalise_organism": organism_rewrites,
        "pubchem": "no request was sent to " + PUBCHEM + "; the refusal the main run recorded "
                   "(paper/results/heldout_run_meta.json) was handed back for every request to it "
                   "that is not in the cache",
        "network": dict(H.NET),
        "queries_with_a_failed_request_by_host": dict(sorted(collections.Counter(
            h for x in lines if x["policy"] == "C" for h in str(x["c_hosts_failed"]).split(";") if h).items())),
        # An error body can print the caller's network address; it is not kept.
        "network_failures": [dict(f, error=_IPV4.sub("<network address removed>", f["error"]))
                             for f in H.NET_FAILURES],
        "hosts_asked": dict(sorted(collections.Counter(host for _, host, _ in H.NET_EVENTS).items())),
        "http_cache_files": len(list(H.CACHE_DIR.glob("*.json.gz"))),
        "runtime_seconds": round(time.time() - started),
    }
    (RESULTS / "heldout_supplement_meta.json").write_text(
        json.dumps(meta, indent=1, ensure_ascii=False) + "\n")
    print(f"label tasks {len(tasks)} in {len(batch_files)} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
