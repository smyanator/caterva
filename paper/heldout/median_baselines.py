#!/usr/bin/env python3
"""Does the keyword filter's advantage come from its words or from its place in
the page order? (post hoc, 2026-12-29)

    python paper/heldout/median_baselines.py

Three referees of this manuscript made the same objection independently: BRENDA
lists a page's matching rows in ascending order of the value, and B2, B3 and B5
return the FIRST row that survives their words, so they return the smallest
surviving constant, while the resolver prefers rows and then takes a median.
The attribution outcome cannot see that difference -- it judges what a row
describes, not what it says -- so a filter that is level with the resolver on
attribution may still be a worse answer to a modeller's question.

This script separates the two halves. It runs each keyword filter twice on the
first sample's saved pages: once returning the first surviving row, as the
registered baselines do, and once returning the median surviving row, by the
resolver's own convention (the lower of the two middle rows). Both variants
refuse exactly the same queries, because they share a word list and differ only
in which survivor they pick, so any difference in the score is value selection
alone, and any difference in the returned number is the bias the referees
describe.

It is scoreable with no new labelling only because the first sample labelled
EVERY row that matches a query, not only the rows some arm returned. The later
two samples labelled the returned rows alone, so the same question cannot be
asked of them without annotating more rows (15 more for a B5 median on the
third sample, by the lower-middle convention).

Post hoc and descriptive. No protocol registers an outcome about values or
about a median variant, and the first sample's own comparisons are exploratory
to begin with. Reads only files under paper/. Writes
paper/results/heldout_median_baselines.json and .md.
"""
from __future__ import annotations

import csv
import json
import statistics
from collections import defaultdict
from pathlib import Path

import numpy as np

from keyword_baselines import RULES, is_error, is_usable, labels, table
from score_heldout import norm, wilson

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"
SEED, DRAWS = 20261229, 10_000
PICKS = ("first", "median")


def middle(rows: list) -> int:
    """Index of the median row: the lower of the two middle ones, as Caterva."""
    return (len(rows) - 1) // 2


def number(text: str):
    """The row's value, or None where the cell does not parse as one number."""
    cleaned = (text or "").strip().replace("\u2212", "-")
    try:
        return float(cleaned)
    except ValueError:
        return None


def main() -> None:
    lines = [q for q in table(RESULTS / "heldout_queries.csv") if q["kind"] == "answerable"]
    by_table = defaultdict(list)
    for row in table(RESULTS / "heldout_rows.csv"):
        if row["in_any_organism_parse"] == "1":
            by_table[row["ec"], row["quantity"]].append(row)
    ran = {(q["query_id"], q["policy"]): q["row_id"] if q["status"] == "answered" else None for q in lines}
    queries = [q for q in lines if q["policy"] == "B2"]

    picks, matching, value, survivors = {}, {}, {}, {}
    for q in queries:
        key = (norm(q["query_organism"]), norm(q["query_compound"]))
        rows = [r for r in by_table[q["ec"], q["quantity"]] if (norm(r["organism"]), norm(r["compound"])) == key]
        qid = q["query_id"]
        matching[qid] = [r["row_id"] for r in rows]
        for r in rows:
            value[qid, r["row_id"]] = number(r.get("value", ""))
        for policy, drop in RULES.items():
            kept = [r["row_id"] for r in rows if not drop(r["commentary"])]
            survivors[qid, policy] = kept
            picks[qid, policy, "first"] = kept[0] if kept else None
            picks[qid, policy, "median"] = kept[middle(kept)] if kept else None
        # The registered run is reproduced by the first-row variant, which is
        # what makes the median variant a like-for-like comparison.
        assert picks[qid, "B2", "first"] == ran[qid, "B2"], f"B2 is not reproduced on {qid}"

    enzymes = sorted({q["ec"] for q in queries})
    resample = np.random.default_rng(SEED).integers(0, len(enzymes), (DRAWS, len(enzymes)))

    def interval(num: list, den: list) -> list:
        value = np.asarray(num)[resample].sum(1) / np.maximum(np.asarray(den)[resample].sum(1), 1)
        return [round(100 * float(x), 1) for x in np.percentile(value, [2.5, 97.5])]

    out: dict = {"post_hoc": True, "seed": SEED, "draws": DRAWS, "queries": len(queries),
                 "convention": "median = the lower of the two middle surviving rows",
                 "arms": {}, "value_shift": {}, "annotators": {}}

    # How often the two variants differ at all, and by how much, independently
    # of any label: this is the half the attribution score cannot see.
    for policy in RULES:
        differ = [q["query_id"] for q in queries
                  if picks[q["query_id"], policy, "first"] != picks[q["query_id"], policy, "median"]]
        ratios = []
        for qid in differ:
            lo = value[qid, picks[qid, policy, "first"]]
            hi = value[qid, picks[qid, policy, "median"]]
            if lo and hi and lo > 0 and hi > 0:
                ratios.append(hi / lo)
        out["value_shift"][policy] = {
            "answered": sum(1 for q in queries if picks[q["query_id"], policy, "first"]),
            "several_survivors": sum(1 for q in queries if len(survivors[q["query_id"], policy]) > 1),
            "different_row": len(differ),
            "both_values_parse": len(ratios),
            "median_is_higher": sum(r > 1 for r in ratios),
            "median_is_lower": sum(r < 1 for r in ratios),
            "same_value": sum(r == 1 for r in ratios),
            "geometric_mean_ratio": round(float(statistics.geometric_mean(ratios)), 3) if ratios else None,
            "median_ratio": round(float(statistics.median(ratios)), 3) if ratios else None,
            "largest_ratio": round(max(ratios), 3) if ratios else None,
        }

    # The first sample's registered rate is errors over queries ANSWERED; the
    # later two register errors over queries ASKED. Nothing in the paper put
    # the first sample on that second scale, so a reader comparing Table 3 with
    # Tables 5 and 6 was comparing two denominators. This block supplies it.
    out["errors_over_queries_asked"] = {}
    for annotator in "AB":
        given = labels(annotator)
        asked: dict = {}
        for policy in (*RULES, "C", "B1"):
            got = {q["query_id"]: (picks[q["query_id"], policy, "first"] if policy in RULES
                                   else ran[q["query_id"], policy]) for q in queries}
            flag = {i: int(bool(r) and is_error(given[i, r])) for i, r in got.items()}
            per = [[sum(flag[q["query_id"]] for q in queries if q["ec"] == e),
                    sum(1 for q in queries if q["ec"] == e)] for e in enzymes]
            asked[policy] = {"errors": sum(flag.values()), "asked": len(queries),
                             "percent": round(100 * sum(flag.values()) / len(queries), 1),
                             "cluster_bootstrap_95": interval(*zip(*per))}
        out["errors_over_queries_asked"][f"annotator_{annotator}"] = asked

    for annotator in "AB":
        given = labels(annotator)
        block: dict = {}
        for policy in RULES:
            for pick in PICKS:
                got = {q["query_id"]: picks[q["query_id"], policy, pick] for q in queries}
                wrong = {i: is_error(given[i, r]) for i, r in got.items() if r}
                per = [[sum(wrong.get(q["query_id"], False) for q in queries if q["ec"] == e),
                        sum(q["query_id"] in wrong for q in queries if q["ec"] == e)] for e in enzymes]
                k, n = sum(wrong.values()), len(wrong)
                block[f"{policy}-{pick}"] = {
                    "errors": k, "answered": n, "error_percent": round(100 * k / n, 1),
                    "wilson_95": [round(100 * x, 1) for x in wilson(k, n)],
                    "cluster_bootstrap_95": interval(*zip(*per)),
                    "usable_answers": sum(bool(r) and is_usable(given[i, r]) for i, r in got.items()),
                    "error_classes": {c: sum(bool(r) and given[i, r]["row_status"] == c for i, r in got.items())
                                      for c in ("variant", "tagged", "altered", "isozyme")},
                }
            a, b = block[f"{policy}-first"], block[f"{policy}-median"]
            out["arms"].setdefault(policy, {})[f"annotator_{annotator}"] = {
                "first_errors": a["errors"], "median_errors": b["errors"],
                "median_minus_first": b["errors"] - a["errors"],
                "first_usable": a["usable_answers"], "median_usable": b["usable_answers"],
            }
        out["annotators"][annotator] = block

    (RESULTS / "heldout_median_baselines.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")

    md = ["# First surviving row against median surviving row (post hoc)", "",
          "Rules and reasoning: `paper/heldout/median_baselines.py`. First sample only, because it is the only",
          "one that labelled every matching row. AI labels, unadjudicated. Intervals: enzyme-cluster bootstrap,",
          "95%. Nothing here is registered by any protocol.", "",
          "## What changes when the arm takes the median instead of the first survivor", "",
          "| filter | answered | several survivors | different row | both parse | median higher / lower / equal |"
          " geometric mean | median | largest |", "|---|---|---|---|---|---|---|---|---|"]
    for policy, v in out["value_shift"].items():
        md.append(f"| {policy} | {v['answered']} | {v['several_survivors']} | {v['different_row']} | "
                  f"{v['both_values_parse']} | {v['median_is_higher']} / {v['median_is_lower']} / {v['same_value']} | "
                  f"{v['geometric_mean_ratio']} | {v['median_ratio']} | {v['largest_ratio']} |")
    md += ["", "## What it costs on the attribution score", "",
           "| arm | errors, of answered | interval | usable answers | variant / tagged / altered |",
           "|---|---|---|---|---|"]
    for name, r in out["annotators"]["A"].items():
        cl = r["error_classes"]
        md.append(f"| {name} | {r['errors']}/{r['answered']} = {r['error_percent']}% | "
                  f"{r['cluster_bootstrap_95'][0]} to {r['cluster_bootstrap_95'][1]} | {r['usable_answers']} | "
                  f"{cl['variant']} / {cl['tagged']} / {cl['altered']} |")
    md += ["", "Annotator B's counts are in the JSON.", ""]
    (RESULTS / "heldout_median_baselines.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
