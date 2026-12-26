#!/usr/bin/env python3
"""Query enumeration from the PAGE, as PROTOCOL.md words it, and its comparison
with what the harness enumerated from the parser's rows.

    .venv/bin/python paper/heldout/enumerate_page_queries.py

Written on 2026-12-24 (UTC), AFTER the held-out results were seen, in answer to
check 2 of paper/heldout/AUDIT.md. It imports nothing from Caterva: the pages
are read with paper/heldout/page_reader.py (BeautifulSoup only); the parser's
side is read from the committed result files, not by calling the parser:

    paper/results/heldout_rows.csv     the rows Caterva's parser yielded
    paper/results/heldout_queries.csv  the queries that were asked

PAGE RULE (PROTOCOL.md, "Queries")
----------------------------------
Candidates of a table: the distinct (organism cell, compound cell) pairs of its
page rows that carry a value (a number or a range). A row whose value cell
reads "additional information" has no value of that quantity to return, so it
is not "a row of that quantity" here; the count with those rows included is
also reported. Rank: sha256(ec + "|" + Km/kcat/Ki + "|" + organism + "|" +
compound), UTF-8, ascending hex, first 5: the harness's own hash, on the page's
cells. Unanswerable: the first of Homo sapiens, Mus musculus, Rattus
norvegicus, Escherichia coli, Saccharomyces cerevisiae with no valued row in
the table (organism cell equal to the name or beginning with the name and a
space, case-insensitive: the harness's reading), with the first-ranked compound.

PAGE ROWS AGAINST PARSED ROWS
-----------------------------
Per table, the parser's rows (in its order) are aligned with the page rows (in
page order) by an order-preserving alignment: two rows can be paired only when
the number is equal (for a range, its lower bound, which is what the parser
carries) and the first reference id is equal; among such alignments the one
with the most rows paired, and then the most equal organism, compound and
commentary cells, is taken. A page row with no partner is "not yielded". A
pair whose organism or compound cell differs is a "cell misread".

OUTPUT
------
paper/results/heldout_page_enumeration.json   every count
paper/results/heldout_page_rule_queries.csv   the page-rule queries, asked or not
paper/results/heldout_parser_misreads.csv     one line per valued page row not yielded or misread
paper/results/heldout_parser_misreads.md      the same, counted per EC and quantity
"""
from __future__ import annotations

import collections
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RESULTS = ROOT / "paper" / "results"
PAGES_DIR = HERE / "pages"
sys.path.insert(0, str(HERE))

import page_reader as pr  # noqa: E402

QUANTITIES = ("km", "kcat", "ki")
PROTOCOL_SPELLING = {"km": "Km", "kcat": "kcat", "ki": "Ki"}
PER_TABLE = 5
UNANSWERABLE_ORGANISMS = ("Homo sapiens", "Mus musculus", "Rattus norvegicus",
                          "Escherichia coli", "Saccharomyces cerevisiae")


def query_hash(ec: str, quantity: str, organism: str, compound: str) -> str:
    text = ec + "|" + PROTOCOL_SPELLING[quantity] + "|" + organism + "|" + compound
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sample() -> list[str]:
    with open(HERE / "fetch_log.tsv", newline="") as fh:
        return [r["ec"] for r in csv.DictReader(fh, delimiter="\t") if r["eligible"] == "yes"]


def nospace(text) -> str:
    return "".join(str(text or "").split()).lower()


def first_reference(text) -> str:
    found = re.match(r"\s*(\d+)", text or "")
    return found.group(1) if found else ""


def parsed_number(value: str) -> float:
    """heldout_rows.csv writes a number as repr(float) and a range as
    "<low>-<high>"; the parser carries the lower bound."""
    found = re.match(r"^(.*?[0-9.])-(\d.*)$", value)
    return float(found.group(1)) if found else float(value)


def align(page_rows: list[dict], parsed_rows: list[dict]) -> dict[int, int]:
    """{page index: parsed index}; see the module text."""
    n, m = len(page_rows), len(parsed_rows)
    page_key = [(pr.value_number(r), first_reference(r["reference"])) for r in page_rows]
    parsed_key = [(parsed_number(r["value"]), first_reference(r["reference"])) for r in parsed_rows]

    def pair(i: int, j: int):
        if page_key[i][0] is None or page_key[i] != parsed_key[j]:
            return None
        x, y = page_rows[i], parsed_rows[j]
        return (1000 + 4 * (nospace(x["organism"]) == nospace(y["organism"]))
                + 2 * (nospace(x["compound"]) == nospace(y["compound"]))
                + (nospace(x["commentary"]) == nospace(y["commentary"])))

    best = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            value = max(best[i + 1][j], best[i][j + 1])
            s = pair(i, j)
            if s is not None:
                value = max(value, s + best[i + 1][j + 1])
            best[i][j] = value
    out, i, j = {}, 0, 0
    while i < n and j < m:
        s = pair(i, j)
        if s is not None and best[i][j] == s + best[i + 1][j + 1]:
            out[i] = j
            i, j = i + 1, j + 1
        elif best[i][j] == best[i][j + 1]:
            j += 1
        else:
            i += 1
    return out


def organism_has_rows(rows: list[dict], name: str) -> bool:
    target = pr.norm(name)
    return any(pr.norm(r["organism"]) == target or pr.norm(r["organism"]).startswith(target + " ")
               for r in rows)


def page_rule(ec: str, quantity: str, rows: list[dict]) -> dict:
    """The page-rule queries of one table, from its page rows."""
    valued = [r for r in rows if r["has_value"]]
    pairs = sorted({(r["organism"], r["compound"]) for r in valued},
                   key=lambda p: query_hash(ec, quantity, p[0], p[1]))
    answerable = [{"ec": ec, "quantity": quantity, "kind": "answerable", "page_rank": rank,
                   "hash": query_hash(ec, quantity, organism, compound),
                   "organism": organism, "compound": compound, "n_page_pairs": len(pairs)}
                  for rank, (organism, compound) in enumerate(pairs[:PER_TABLE], 1)]
    unanswerable = None
    if pairs:
        absent = next((o for o in UNANSWERABLE_ORGANISMS if not organism_has_rows(valued, o)), None)
        if absent is not None:
            unanswerable = {"ec": ec, "quantity": quantity, "kind": "unanswerable", "page_rank": "",
                            "hash": "", "organism": absent, "compound": pairs[0][1],
                            "n_page_pairs": len(pairs)}
    return {"pairs": pairs, "answerable": answerable, "unanswerable": unanswerable,
            "pairs_counting_valueless_rows": len({(r["organism"], r["compound"]) for r in rows})}


def compute() -> dict:
    """Everything, as one structure (also used by run_supplement.py)."""
    parsed = collections.defaultdict(list)
    with open(RESULTS / "heldout_rows.csv", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["in_any_organism_parse"] == "1":
                parsed[(r["ec"], r["quantity"])].append(r)
    asked = collections.defaultdict(list)
    with open(RESULTS / "heldout_queries.csv", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["policy"] == "C":
                asked[(r["ec"], r["quantity"])].append(r)

    tables, misreads = {}, []
    for ec in sample():
        page = pr.read_tables(pr.read_page(PAGES_DIR / f"brenda_{ec}.html.gz"))
        for q in QUANTITIES:
            rows, yielded = page[q]["rows"], parsed[(ec, q)]
            pairing = align(rows, yielded)
            for row in rows:
                j = pairing.get(row["index"])
                row["parser_row_id"] = "" if j is None else yielded[j]["row_id"]
                row["parser_organism"] = "" if j is None else yielded[j]["organism"]
                row["parser_compound"] = "" if j is None else yielded[j]["compound"]
                row["parser_has_compound_name"] = "" if j is None else yielded[j]["has_compound_name"]
                kinds = []
                if j is None:
                    kinds.append("not_yielded")
                else:
                    if row["organism"] != yielded[j]["organism"]:
                        kinds.append("organism_cell_misread")
                    if row["compound"] != yielded[j]["compound"]:
                        kinds.append("compound_cell_misread")
                    if row["commentary"] != yielded[j]["commentary"]:
                        kinds.append("commentary_cell_differs")
                row["misread"] = kinds
                if kinds:
                    misreads.append({"ec": ec, "quantity": q, "page_row_id": f"{ec}:{q}:p{row['index']}",
                                     "kind": "+".join(kinds), "value_kind": row["value_kind"],
                                     "page_value": row["value_text"], "page_compound": row["compound"],
                                     "page_organism": row["organism"], "page_commentary": row["commentary"],
                                     "page_reference": row["reference"],
                                     "parser_row_id": row["parser_row_id"],
                                     "parser_organism": row["parser_organism"],
                                     "parser_compound": row["parser_compound"],
                                     "parser_commentary": "" if j is None else yielded[j]["commentary"]})
            rule = page_rule(ec, q, rows)
            harness_pairs = {(r["organism"], r["compound"]) for r in yielded if r["has_compound_name"] == "1"}
            tables[(ec, q)] = {
                "ec": ec, "quantity": q, "table_on_page": page[q]["present"],
                "summary_lines": page[q]["summary_lines"], "short_rows": page[q]["short_rows"],
                "rows": rows, "parsed_rows": yielded, "pairing": pairing,
                "parsed_rows_without_a_page_row": [r["row_id"] for j, r in enumerate(yielded)
                                                   if j not in set(pairing.values())],
                "rule": rule, "harness_pairs": harness_pairs, "asked": asked[(ec, q)],
            }
    return {"tables": tables, "misreads": misreads}


def compare(data: dict) -> dict:
    """Counts, and the page-rule queries marked asked or not."""
    tables = data["tables"]
    c = collections.Counter()
    page_queries, asked_not_page, organism_not_on_page, unanswerable_diff = [], [], [], []
    tables_differing, per_table = [], []
    for (ec, q), t in tables.items():
        rows = t["rows"]
        c["tables"] += 1
        c["tables_on_page"] += t["table_on_page"]
        c["summary_lines_skipped"] += t["summary_lines"]
        c["page_rows"] += len(rows)
        c["parsed_rows"] += len(t["parsed_rows"])
        c["parsed_rows_paired_with_a_page_row"] += len(t["pairing"])
        c["parsed_rows_without_a_page_row"] += len(t["parsed_rows_without_a_page_row"])
        for r in rows:
            c["page_rows_" + r["value_kind"].replace(" ", "_")] += 1
            if "not_yielded" in r["misread"]:
                c["not_yielded"] += 1
                c["not_yielded_" + r["value_kind"].replace(" ", "_")] += 1
            for kind in ("organism_cell_misread", "compound_cell_misread", "commentary_cell_differs"):
                c[kind] += kind in r["misread"]
            c["rows_with_organism_or_compound_misread"] += bool(
                {"organism_cell_misread", "compound_cell_misread"} & set(r["misread"]))
        page_pairs, harness_pairs = set(t["rule"]["pairs"]), t["harness_pairs"]
        c["page_pairs"] += len(page_pairs)
        c["page_pairs_counting_valueless_rows"] += t["rule"]["pairs_counting_valueless_rows"]
        c["harness_pairs"] += len(harness_pairs)
        c["page_pairs_not_in_harness"] += len(page_pairs - harness_pairs)
        c["harness_pairs_not_on_page"] += len(harness_pairs - page_pairs)

        asked_a = {(r["query_organism"], r["query_compound"]): r["query_id"]
                   for r in t["asked"] if r["kind"] == "answerable"}
        asked_u = [r for r in t["asked"] if r["kind"] == "unanswerable"]
        rule_a = {(x["organism"], x["compound"]): x for x in t["rule"]["answerable"]}
        c["page_rule_answerable"] += len(rule_a)
        c["asked_answerable"] += len(asked_a)
        c["answerable_in_both"] += len(set(rule_a) & set(asked_a))
        page_organisms = {r["organism"] for r in rows}
        for key, x in rule_a.items():
            page_queries.append(dict(x, asked_as=asked_a.get(key, "")))
            c["page_rule_answerable_never_asked"] += key not in asked_a
        for key, query_id in asked_a.items():
            if key not in rule_a:
                c["asked_answerable_not_page_rule"] += 1
                reason = ("the pair is on the page but not among its first five by hash"
                          if key in page_pairs else
                          "the organism cell is not on the page" if key[0] not in page_organisms else
                          "the pair is not on the page")
                asked_not_page.append({"query_id": query_id, "organism": key[0], "compound": key[1],
                                       "why": reason})
            if key[0] not in page_organisms:
                organism_not_on_page.append({"query_id": query_id, "organism": key[0], "compound": key[1]})
        rule_u = t["rule"]["unanswerable"]
        c["page_rule_unanswerable"] += rule_u is not None
        c["asked_unanswerable"] += len(asked_u)
        asked_u_key = {(r["query_organism"], r["query_compound"]): r["query_id"] for r in asked_u}
        if rule_u is not None:
            key = (rule_u["organism"], rule_u["compound"])
            page_queries.append(dict(rule_u, asked_as=asked_u_key.get(key, "")))
            c["page_rule_unanswerable_never_asked"] += key not in asked_u_key
        for key, query_id in asked_u_key.items():
            same = rule_u is not None and key == (rule_u["organism"], rule_u["compound"])
            c["unanswerable_in_both"] += same
            if rule_u is not None:
                c["unanswerable_same_organism"] += key[0] == rule_u["organism"]
            if not same:
                unanswerable_diff.append({
                    "query_id": query_id, "asked_organism": key[0], "asked_compound": key[1],
                    "page_rule_organism": "" if rule_u is None else rule_u["organism"],
                    "page_rule_compound": "" if rule_u is None else rule_u["compound"]})
        differs = set(rule_a) != set(asked_a)
        if differs:
            tables_differing.append(f"{ec}:{q}")
        per_table.append({"ec": ec, "quantity": q, "table_on_page": t["table_on_page"],
                          "page_rows": len(rows), "parsed_rows": len(t["parsed_rows"]),
                          "page_rows_with_value_not_yielded": sum(
                              1 for r in rows if r["has_value"] and "not_yielded" in r["misread"]),
                          "page_rows_without_value": sum(1 for r in rows if not r["has_value"]),
                          "rows_with_organism_or_compound_misread": sum(
                              1 for r in rows
                              if {"organism_cell_misread", "compound_cell_misread"} & set(r["misread"])),
                          "page_pairs": len(page_pairs), "harness_pairs": len(harness_pairs),
                          "answerable_query_set_differs": differs})
    c["not_yielded_with_value"] = c["not_yielded_number"] + c["not_yielded_range"]
    c["page_rows_with_value"] = c["page_rows_number"] + c["page_rows_range"]
    c["tables_with_a_different_answerable_query_set"] = len(tables_differing)
    return {"counts": dict(sorted(c.items())), "page_queries": page_queries,
            "asked_answerable_not_page_rule": asked_not_page,
            "asked_queries_naming_an_organism_cell_not_on_the_page": organism_not_on_page,
            "unanswerable_asked_differently_from_page_rule": unanswerable_diff,
            "tables_with_a_different_answerable_query_set": tables_differing,
            "per_table": per_table}


def not_yielded_organisms(data: dict) -> list:
    counter = collections.Counter(
        r["organism"] for t in data["tables"].values() for r in t["rows"]
        if r["has_value"] and "not_yielded" in r["misread"])
    return sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))


def main() -> int:
    data = compute()
    result = compare(data)
    counts = result["counts"]

    # A second count of "not yielded", by distinct row content instead of by
    # row, to compare with a reader that does not align but subtracts sets.
    distinct = collections.Counter()
    for t in data["tables"].values():
        def content(organism, compound, number, reference, commentary):
            return (nospace(organism), nospace(compound), number, first_reference(reference),
                    nospace(commentary))
        got = {content(r["organism"], r["compound"], parsed_number(r["value"]), r["reference"],
                       r["commentary"]) for r in t["parsed_rows"]}
        seen = set()
        for r in t["rows"]:
            key = (r["value_kind"],) + content(r["organism"], r["compound"], pr.value_number(r),
                                               r["reference"], r["commentary"])
            if key in seen:
                continue
            seen.add(key)
            distinct["distinct_page_rows"] += 1
            if key[1:] not in got:
                distinct["distinct_page_rows_whose_content_is_not_in_the_parse"] += 1
                distinct["of_those_" + r["value_kind"].replace(" ", "_")] += 1

    summary = {
        "written": "2026-12-24 (UTC), after the held-out results were seen; see paper/heldout/DEVIATIONS.md, 3",
        "reader": "paper/heldout/page_reader.py (BeautifulSoup; no Caterva import)",
        "script": "paper/heldout/enumerate_page_queries.py",
        "counts": counts,
        "count_by_distinct_row_content": dict(sorted(distinct.items())),
        "organism_cells_of_valued_rows_not_yielded": [
            {"organism": o, "rows": n} for o, n in not_yielded_organisms(data)],
        "page_rule_queries_never_asked": [x for x in result["page_queries"] if not x["asked_as"]],
        "asked_answerable_not_page_rule": result["asked_answerable_not_page_rule"],
        "asked_queries_naming_an_organism_cell_not_on_the_page":
            result["asked_queries_naming_an_organism_cell_not_on_the_page"],
        "unanswerable_asked_differently_from_page_rule":
            result["unanswerable_asked_differently_from_page_rule"],
        "tables_with_a_different_answerable_query_set":
            result["tables_with_a_different_answerable_query_set"],
        "per_table": result["per_table"],
    }
    (RESULTS / "heldout_page_enumeration.json").write_text(
        json.dumps(summary, indent=1, ensure_ascii=False) + "\n")

    with open(RESULTS / "heldout_page_rule_queries.csv", "w", newline="") as fh:
        fields = ["ec", "quantity", "kind", "page_rank", "hash", "organism", "compound",
                  "n_page_pairs", "asked_as"]
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["page_queries"])

    fields = ["ec", "quantity", "page_row_id", "kind", "value_kind", "page_value", "page_compound",
              "page_organism", "page_commentary", "page_reference", "parser_row_id",
              "parser_organism", "parser_compound", "parser_commentary"]
    # Listed: a page row with a value that was not yielded, and a yielded row
    # whose organism or compound cell differs. A row without a value
    # ("additional information") that was not yielded is counted, not listed.
    listed = [m for m in data["misreads"]
              if "misread" in m["kind"]
              or ("not_yielded" in m["kind"] and m["value_kind"] in ("number", "range"))]
    with open(RESULTS / "heldout_parser_misreads.csv", "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(listed)
    write_report(data, result, listed)
    print(json.dumps({k: v for k, v in summary.items() if k not in ("per_table",)}, indent=1,
                     ensure_ascii=False))
    return 0


def write_report(data: dict, result: dict, listed: list) -> None:
    c = result["counts"]
    out = []
    add = out.append
    add("# Held-out pages: what Caterva's table parser did not read, or read wrongly")
    add("")
    add("Written by `paper/heldout/enumerate_page_queries.py` on 2026-12-24 (UTC), after the")
    add("held-out results were seen, in answer to check 2 of `paper/heldout/AUDIT.md`.")
    add("PROTOCOL.md says a parser failure on a held-out page counts against policy C and is")
    add("reported as such. `paper/results/heldout_run_meta.json` lists `parse_failures: []`")
    add("because it counts exceptions only. This file counts the silent ones.")
    add("")
    add("The page side is `paper/heldout/page_reader.py`, which imports nothing from Caterva.")
    add("The parser side is `paper/results/heldout_rows.csv` as committed (the rows of")
    add("`parse_brenda_km_html(..., target_organism=None)`). Rows are aligned per table, in")
    add("order, on the number and the first reference id. One line per affected page row is")
    add("in `paper/results/heldout_parser_misreads.csv`.")
    add("")
    add("## Totals over the 39 pages")
    add("")
    add("| count | rows |")
    add("|---|---|")
    add(f"| tables looked for (39 pages x Km, kcat, Ki) | {c['tables']} |")
    add(f"| tables present on a page | {c['tables_on_page']} |")
    add(f"| page rows (summary lines of collapsed groups, {c['summary_lines_skipped']}, not counted) | {c['page_rows']} |")
    add(f"| of them with a value (number {c['page_rows_number']}, range {c['page_rows_range']}) | {c['page_rows_with_value']} |")
    add(f"| of them \"additional information\" (no value) | {c.get('page_rows_additional_information', 0)} |")
    add(f"| rows the parser yielded | {c['parsed_rows']} |")
    add(f"| parser rows paired with a page row | {c['parsed_rows_paired_with_a_page_row']} |")
    add(f"| parser rows with no page row | {c['parsed_rows_without_a_page_row']} |")
    add(f"| page rows not yielded | {c['not_yielded']} |")
    add(f"| of them with a value (number {c.get('not_yielded_number', 0)}, range {c.get('not_yielded_range', 0)}) | {c['not_yielded_with_value']} |")
    add(f"| of them \"additional information\" | {c.get('not_yielded_additional_information', 0)} |")
    add(f"| yielded rows whose organism cell differs from the page | {c['organism_cell_misread']} |")
    add(f"| yielded rows whose compound cell differs from the page | {c['compound_cell_misread']} |")
    add(f"| yielded rows with either cell misread | {c['rows_with_organism_or_compound_misread']} |")
    add("")
    share = 100.0 * c["not_yielded_with_value"] / c["page_rows"]
    share_valued = 100.0 * c["not_yielded_with_value"] / c["page_rows_with_value"]
    add(f"Valued page rows not yielded: {c['not_yielded_with_value']}/{c['page_rows']} = {share:.1f}% of page rows,")
    add(f"{c['not_yielded_with_value']}/{c['page_rows_with_value']} = {share_valued:.1f}% of valued page rows.")
    add("An \"additional information\" row carries no value, so not yielding it loses no")
    add("measurement; those rows are counted above and are not listed below or in the CSV.")
    add("")
    add("## Organism cells of the valued rows not yielded")
    add("")
    add("| organism cell on the page | valued rows not yielded |")
    add("|---|---|")
    for organism, n in not_yielded_organisms(data):
        add(f"| {organism} | {n} |")
    add("")
    add("## Per EC number and quantity")
    add("")
    add("Tables with no affected row are left out.")
    add("")
    add("| EC | quantity | page rows | parser rows | valued rows not yielded | rows with organism or compound misread |")
    add("|---|---|---|---|---|---|")
    for t in result["per_table"]:
        if t["page_rows_with_value_not_yielded"] or t["rows_with_organism_or_compound_misread"]:
            add(f"| {t['ec']} | {PROTOCOL_SPELLING[t['quantity']]} | {t['page_rows']} | {t['parsed_rows']} "
                f"| {t['page_rows_with_value_not_yielded']} | {t['rows_with_organism_or_compound_misread']} |")
    add("")
    add("## Cells misread")
    add("")
    add("| page row | value | page organism | parser organism | page compound | parser compound | parser row |")
    add("|---|---|---|---|---|---|---|")
    for m in listed:
        if "misread" in m["kind"]:
            add(f"| {m['page_row_id']} | {m['page_value']} | {m['page_organism']} | {m['parser_organism']} "
                f"| {m['page_compound']} | {m['parser_compound']} | {m['parser_row_id']} |")
    add("")
    add("## Valued rows not yielded")
    add("")
    add("| page row | value | compound | organism | commentary | reference |")
    add("|---|---|---|---|---|---|")
    for m in listed:
        if m["kind"] == "not_yielded" and m["value_kind"] in ("number", "range"):
            add(f"| {m['page_row_id']} | {m['page_value']} | {m['page_compound']} | {m['page_organism']} "
                f"| {m['page_commentary']} | {m['page_reference']} |")
    add("")
    add("BRENDA data are CC BY 4.0 (Chang et al. 2021, Nucleic Acids Res. 49:D498).")
    (RESULTS / "heldout_parser_misreads.md").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
