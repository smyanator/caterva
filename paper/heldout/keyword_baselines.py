#!/usr/bin/env python3
"""Do a few keywords do as well as the resolver? (post hoc, 2026-12-26)

    python paper/heldout/keyword_baselines.py

The protocol's filtered baseline, B2, never reads the commentary, so it cannot
say whether the resolver's gain needs a resolver. These three do read it. Their
rules were written before this script was first run, but after the main results
were known, so the comparison is post hoc. Each takes B2's candidates (rows
whose organism and compound equal the query's, in page order), drops some by a
pattern, returns the first left, and refuses when none is.

  B3  drops commentary with "mutant", "mutation", "mutated" or "variant"
  B4  B3's words, or a substitution code (Y124C, Tyr124Cys)
  B5  B4's, or "tag", "tagged", "fusion", "fused", "immobilised"

B5's words were chosen knowing what the resolver missed; it shows what was
reachable, and is not a fair competitor. No new labels: every row that matches
a query exactly was labelled blind in the main run. Reads only files under
paper/. Writes paper/results/heldout_keyword_baselines.json and .md.
"""
from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from pathlib import Path

import numpy as np

from score_heldout import mcnemar_exact, norm, wilson

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"
WORDS = re.compile(r"\b(?:mutants?|mutations?|mutated|variants?)\b", re.I)
AA3 = "Ala|Arg|Asn|Asp|Cys|Gln|Glu|Gly|His|Ile|Leu|Lys|Met|Phe|Pro|Ser|Thr|Trp|Tyr|Val"
CODE = re.compile(rf"\b[ACDEFGHIKLMNPQRSTVWY]\d{{1,4}}[ACDEFGHIKLMNPQRSTVWY]\b|\b(?:{AA3})-?\d{{1,4}}-?(?:{AA3})\b")
CONSTRUCT = re.compile(r"tag\b|\btagged\b|\bfusion\b|\bfused\b|\bimmobili[sz]ed\b", re.I)
RULES = {
    "B2": lambda t: False,
    "B3": lambda t: bool(WORDS.search(t)),
    "B4": lambda t: bool(WORDS.search(t) or CODE.search(t)),
    "B5": lambda t: bool(WORDS.search(t) or CODE.search(t) or CONSTRUCT.search(t)),
}
POLICIES = [*RULES, "C"]
SEED, DRAWS = 20261224, 10_000


def table(path: Path, delimiter: str = ",") -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter=delimiter))


def labels(annotator: str) -> dict:
    index = {(t["query_id"], t["row_id"]): t["id"] for t in table(HERE / "labels" / "task_index.tsv", "\t")}
    given = {}
    for path in sorted((HERE / "labels" / f"annotator_{annotator}").glob("*.tsv")):
        given.update({line["id"]: line for line in table(path, "\t")})
    return {pair: given[task] for pair, task in index.items()}


def is_error(label: dict) -> bool:
    return (label["organism_match"] == "no" or label["compound_match"] == "different"
            or label["row_status"] in ("variant", "tagged", "altered"))


def is_usable(label: dict) -> bool:
    return (label["organism_match"], label["compound_match"], label["row_status"]) == ("yes", "same", "usable")


def main() -> None:
    lines = [q for q in table(RESULTS / "heldout_queries.csv") if q["kind"] == "answerable"]
    by_table = defaultdict(list)
    for row in table(RESULTS / "heldout_rows.csv"):
        if row["in_any_organism_parse"] == "1":
            by_table[row["ec"], row["quantity"]].append(row)
    ran = {(q["query_id"], q["policy"]): q["row_id"] if q["status"] == "answered" else None for q in lines}
    queries = [q for q in lines if q["policy"] == "B2"]

    picks, matching = {}, {}
    for q in queries:
        key = (norm(q["query_organism"]), norm(q["query_compound"]))
        rows = [r for r in by_table[q["ec"], q["quantity"]] if (norm(r["organism"]), norm(r["compound"])) == key]
        qid = q["query_id"]
        matching[qid] = [r["row_id"] for r in rows]
        for policy, drop in RULES.items():
            picks[qid, policy] = next((r["row_id"] for r in rows if not drop(r["commentary"])), None)
        picks[qid, "C"] = ran[qid, "C"]
        assert picks[qid, "B2"] == ran[qid, "B2"], f"B2 is not reproduced on {qid}"

    enzymes = sorted({q["ec"] for q in queries})
    resample = np.random.default_rng(SEED).integers(0, len(enzymes), (DRAWS, len(enzymes)))

    def interval(num: list, den: list, num2=None, den2=None) -> list:
        def rate(n, d):
            return np.asarray(n)[resample].sum(1) / np.maximum(np.asarray(d)[resample].sum(1), 1)
        value = rate(num, den) - (rate(num2, den2) if num2 is not None else 0)
        return [round(100 * float(x), 1) for x in np.percentile(value, [2.5, 97.5])]

    out: dict = {"post_hoc": True, "seed": SEED, "draws": DRAWS, "annotators": {}}
    for annotator in "AB":
        given = labels(annotator)
        block: dict = {}
        for scope, chosen in (("answerable", queries),
                              ("several_rows", [q for q in queries if len(matching[q["query_id"]]) > 1])):
            has_usable = {q["query_id"]: any(is_usable(given[q["query_id"], r]) for r in matching[q["query_id"]])
                          for q in chosen}
            result: dict = {}
            wrong = {}
            for policy in POLICIES:
                got = {q["query_id"]: picks[q["query_id"], policy] for q in chosen}
                wrong[policy] = {i: is_error(given[i, r]) for i, r in got.items() if r}
                per = [[sum(wrong[policy].get(q["query_id"], False) for q in chosen if q["ec"] == e),
                        sum(q["query_id"] in wrong[policy] for q in chosen if q["ec"] == e)] for e in enzymes]
                k, n = sum(wrong[policy].values()), len(wrong[policy])
                result[policy] = {
                    "errors": k, "answered": n, "queries": len(chosen), "error_percent": round(100 * k / n, 1),
                    "wilson_95": [round(100 * x, 1) for x in wilson(k, n)],
                    "cluster_bootstrap_95": interval(*zip(*per)),
                    "usable_answers": sum(bool(r) and is_usable(given[i, r]) for i, r in got.items()),
                    "queries_with_a_usable_row": sum(has_usable.values()),
                    "false_refusals": sum(has_usable[i] and not r for i, r in got.items()),
                    "error_classes": {c: sum(bool(r) and given[i, r]["row_status"] == c for i, r in got.items())
                                      for c in ("variant", "tagged", "altered", "isozyme")},
                }
            for policy in RULES:
                both = [q for q in chosen if q["query_id"] in wrong["C"] and q["query_id"] in wrong[policy]]
                c = [wrong["C"][q["query_id"]] for q in both]
                b = [wrong[policy][q["query_id"]] for q in both]
                per = [[sum(x for x, q in zip(v, both) if q["ec"] == e) for e in enzymes] for v in (c, b)]
                den = [sum(q["ec"] == e for q in both) for e in enzymes]
                only_b, only_c = sum(y and not x for x, y in zip(c, b)), sum(x and not y for x, y in zip(c, b))
                result[policy]["paired_with_C"] = {
                    "both_answered": len(both), "only_this_in_error": only_b, "only_C_in_error": only_c,
                    "C_minus_this_points": round(100 * (sum(c) - sum(b)) / len(both), 1),
                    "cluster_bootstrap_95": interval(per[0], den, per[1], den),
                    "mcnemar_exact_p": mcnemar_exact(only_b, only_c),
                }
            block[scope] = result
        out["annotators"][annotator] = block

    (RESULTS / "heldout_keyword_baselines.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    md = ["# Keyword baselines on the held-out set (post hoc)", "",
          "Rules are in `paper/heldout/keyword_baselines.py`. AI labels, unadjudicated. Error: the protocol's",
          "classes. Intervals: enzyme-cluster bootstrap, 95%. B5's words were chosen knowing the results.", ""]
    for annotator, block in out["annotators"].items():
        for scope, result in block.items():
            md += [f"## Annotator {annotator}, {scope.replace('_', ' ')}", "",
                   "| policy | error, of answered | interval | usable answers | false refusals | variant / tagged / altered |"
                   " C minus this, both answered | interval | only this wrong / only C wrong |",
                   "|---|---|---|---|---|---|---|---|---|"]
            for policy in POLICIES:
                r = result[policy]
                p = r.get("paired_with_C")
                cl = r["error_classes"]
                md.append(f"| {policy} | {r['errors']}/{r['answered']} = {r['error_percent']}% | "
                          f"{r['cluster_bootstrap_95'][0]} to {r['cluster_bootstrap_95'][1]} | "
                          f"{r['usable_answers']}/{r['queries_with_a_usable_row']} | {r['false_refusals']} | "
                          f"{cl['variant']} / {cl['tagged']} / {cl['altered']} | "
                          + (f"{p['C_minus_this_points']} | {p['cluster_bootstrap_95'][0]} to {p['cluster_bootstrap_95'][1]} | "
                             f"{p['only_this_in_error']} / {p['only_C_in_error']} |" if p else "| | |"))
            md.append("")
    (RESULTS / "heldout_keyword_baselines.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
