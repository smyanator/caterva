#!/usr/bin/env python3
"""How much of a keyword filter's score is its words, and how much is the page
order it happens to meet? (post hoc, 2026-12-29)

    python paper/heldout/order_permutation.py

Section 7 of the manuscript establishes that BRENDA lists a query's matching
rows in ascending order of the value and that each keyword filter returns the
FIRST row surviving its words, so a filter returns the smallest surviving
constant. `median_baselines.py` then shows that taking the middle survivor
instead costs attribution error, and concludes that part of the filters' good
score is the page order rather than the words.

That conclusion was drawn from one alternative pick. This script replaces it
with the control the objection actually calls for: hold the words fixed and
destroy the order. Under a uniformly random permutation of a page, a filter
that returns its first survivor returns a UNIFORMLY RANDOM survivor, so the
expected error rate is exact, not simulated --

    P(error | query) = (surviving rows that are errors) / (surviving rows)

-- and averaging that over queries gives what the filter would score on the
same pages in no particular order. The difference from the observed rate is
the contribution of the real page order, with the word list held fixed. A
Monte Carlo permutation of the same pages is reported beside it as a check on
the arithmetic, not as the estimate.

The two effects then separate cleanly, because B2's word list is empty:

    B2 first  vs B5 first    what the words add, on the real page order
    B5 first  vs B5 random   what the real order adds, with the words fixed
    B2 random vs B5 random   what the words add with the order destroyed
    B2 first  vs B2 random   what the real order adds with no words at all

The fourth is the one no earlier analysis could give: it is the page order's
effect on a filter that reads nothing, and so it is the order's effect on the
BRENDA page itself rather than on any rule.

Scoreable with no new labelling only because the first sample labelled EVERY
row that matches a query, not only the rows some arm returned (the later two
labelled the returned rows alone). Both annotator runs are reported. Reads only
files under paper/. Writes paper/results/heldout_order_permutation.json and .md.

Post hoc and descriptive: no protocol registers an outcome about page order,
and the first sample's own comparisons are exploratory to begin with. It
recomputes no published number -- it adds a comparison the published numbers
cannot make -- and it cannot speak to the resolver, which does not pick by
position at all.
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from keyword_baselines import RULES, is_error, is_usable, labels, table
from score_heldout import norm

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"
SEED, DRAWS = 20261230, 10_000
#: The pairs the decomposition rests on: (words, order) against (words, order).
#: Every entry reads (first named) minus (second named), and each order contrast
#: is written random-minus-first so that a POSITIVE number means the real page
#: order helps, the same direction as the table's "order effect" column. Writing
#: one of them the other way round gave a +0.47 and a -0.46 for the same
#: quantity in one report, which is how this convention got pinned down.
CONTRASTS = (
    ("B2", "first", "B5", "first", "what the words add, on the real page order"),
    ("B5", "random", "B5", "first", "what the real order adds, words held fixed"),
    ("B2", "random", "B5", "random", "what the words add, order destroyed"),
    ("B2", "random", "B2", "first", "what the real order adds, with no words"),
    ("B3", "random", "B3", "first", "what the real order adds, under B3's words"),
)


def main() -> None:
    lines = [q for q in table(RESULTS / "heldout_queries.csv") if q["kind"] == "answerable"]
    by_table = defaultdict(list)
    for row in table(RESULTS / "heldout_rows.csv"):
        if row["in_any_organism_parse"] == "1":
            by_table[row["ec"], row["quantity"]].append(row)
    ran = {(q["query_id"], q["policy"]): q["row_id"] if q["status"] == "answered" else None for q in lines}
    queries = [q for q in lines if q["policy"] == "B2"]

    # The surviving rows of each query under each word list, in page order.
    survivors: dict = {}
    for q in queries:
        key = (norm(q["query_organism"]), norm(q["query_compound"]))
        rows = [r for r in by_table[q["ec"], q["quantity"]] if (norm(r["organism"]), norm(r["compound"])) == key]
        qid = q["query_id"]
        for policy, drop in RULES.items():
            survivors[qid, policy] = [r["row_id"] for r in rows if not drop(r["commentary"])]
        # The registered run is reproduced by the first-survivor variant. Without
        # this the whole comparison could be against a filter the paper never ran.
        kept = survivors[qid, "B2"]
        assert (kept[0] if kept else None) == ran[qid, "B2"], f"B2 is not reproduced on {qid}"

    enzymes = sorted({q["ec"] for q in queries})
    index = {ec: i for i, ec in enumerate(enzymes)}
    rng = np.random.default_rng(SEED)
    resample = rng.integers(0, len(enzymes), (DRAWS, len(enzymes)))

    out: dict = {
        "post_hoc": True, "seed": SEED, "draws": DRAWS, "queries": len(queries),
        "enzymes": len(enzymes),
        "method": ("under a uniformly random page order a first-survivor filter returns a "
                   "uniformly random survivor, so the expected error rate is exact; the Monte "
                   "Carlo column permutes the same pages and is a check on that arithmetic"),
        "annotators": {},
    }

    for annotator in "AB":
        given = labels(annotator)
        rates: dict = {}
        for policy in RULES:
            # Per query: the chance the filter returns an error, and a usable row,
            # when the page is in no particular order. With one survivor both
            # collapse to the observed value, which is why single-survivor queries
            # cannot carry this comparison and are counted separately below.
            err_first, err_rand, use_first, use_rand, cluster, several = [], [], [], [], [], 0
            answered = 0
            for q in queries:
                qid, ec = q["query_id"], q["ec"]
                kept = survivors[qid, policy]
                if not kept:
                    continue                      # refused under both orders
                answered += 1
                several += len(kept) > 1
                errors = [is_error(given[qid, r]) for r in kept]
                usable = [is_usable(given[qid, r]) for r in kept]
                err_first.append(float(errors[0]))
                err_rand.append(sum(errors) / len(errors))
                use_first.append(float(usable[0]))
                use_rand.append(sum(usable) / len(usable))
                cluster.append(index[ec])
            cluster = np.asarray(cluster)
            # Enzyme-cluster bootstrap, as everywhere else in this paper: resample
            # enzymes, not queries, because one enzyme's rows are not independent.
            per_enzyme = [[np.asarray(v)[cluster == i] for i in range(len(enzymes))]
                          for v in (err_first, err_rand, use_first, use_rand)]

            def interval(which: int) -> list:
                parts = per_enzyme[which]
                totals = np.array([p.sum() for p in parts])
                counts = np.array([p.size for p in parts])
                value = totals[resample].sum(1) / np.maximum(counts[resample].sum(1), 1)
                return [round(100 * float(x), 2) for x in np.percentile(value, [2.5, 97.5])]

            # A paired interval for the order effect: the same queries under both
            # orders, so the difference is taken within enzyme before resampling.
            diff = np.asarray(err_rand) - np.asarray(err_first)
            per_diff = [diff[cluster == i] for i in range(len(enzymes))]
            totals = np.array([p.sum() for p in per_diff])
            counts = np.array([p.size for p in per_diff])
            drawn = totals[resample].sum(1) / np.maximum(counts[resample].sum(1), 1)

            rates[policy] = {
                "answered": answered,
                "several_survivors": several,
                "error_first_percent": round(100 * float(np.mean(err_first)), 2),
                "error_random_percent": round(100 * float(np.mean(err_rand)), 2),
                "error_first_interval": interval(0),
                "error_random_interval": interval(1),
                "usable_first_percent": round(100 * float(np.mean(use_first)), 2),
                "usable_random_percent": round(100 * float(np.mean(use_rand)), 2),
                "usable_first_interval": interval(2),
                "usable_random_interval": interval(3),
                "order_effect_points": round(100 * float(np.mean(diff)), 2),
                "order_effect_interval": [round(100 * float(x), 2)
                                          for x in np.percentile(drawn, [2.5, 97.5])],
            }

        # Monte Carlo check: permute each page and re-run the filter for real.
        check = {}
        for policy in RULES:
            draws = []
            for _ in range(200):
                wrong = total = 0
                for q in queries:
                    kept = survivors[q["query_id"], policy]
                    if not kept:
                        continue
                    pick = kept[rng.integers(0, len(kept))]
                    wrong += is_error(given[q["query_id"], pick])
                    total += 1
                draws.append(100 * wrong / total)
            check[policy] = {"permutations": 200,
                             "mean_error_percent": round(float(np.mean(draws)), 2),
                             "range": [round(float(min(draws)), 2), round(float(max(draws)), 2)]}

        contrasts = {}
        for a_pol, a_ord, b_pol, b_ord, why in CONTRASTS:
            a = rates[a_pol][f"error_{a_ord}_percent"]
            b = rates[b_pol][f"error_{b_ord}_percent"]
            contrasts[f"{a_pol} {a_ord} - {b_pol} {b_ord}"] = {
                "points": round(a - b, 2), "means": [a, b], "reading": why}

        out["annotators"][annotator] = {"arms": rates, "monte_carlo": check, "contrasts": contrasts}

    # The two runs of the first sample differ on 3 of 1044 rows and on none of
    # the error verdicts, so the two error tables are identical by agreement and
    # not by a copied column. Stated here because an identical table reads as a
    # bug, and because it is also a fact about how little these runs diverge.
    a_given, b_given = labels("A"), labels("B")
    out["annotator_agreement"] = {
        "rows": len(a_given),
        "rows_labelled_differently": sum(
            (a_given[k]["organism_match"], a_given[k]["compound_match"], a_given[k]["row_status"])
            != (b_given[k]["organism_match"], b_given[k]["compound_match"], b_given[k]["row_status"])
            for k in a_given),
        "rows_whose_error_verdict_differs": sum(is_error(a_given[k]) != is_error(b_given[k]) for k in a_given),
        "note": "identical error columns below follow from this, not from a copied column",
    }

    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "heldout_order_permutation.json").write_text(
        json.dumps(out, indent=2, sort_keys=False) + "\n", encoding="utf-8")

    a = out["annotators"]["A"]
    lines_md = [
        "# Words or page order? The order-permutation control",
        "",
        "Post hoc, first sample, annotator run A unless said otherwise; provisional",
        "labels that no human has checked. Generated by",
        "`paper/heldout/order_permutation.py`; every number here is in",
        "`heldout_order_permutation.json`.",
        "",
        "Under a uniformly random page order a first-survivor filter returns a uniformly",
        "random survivor, so the *random* column is exact rather than simulated. The",
        "Monte Carlo row below permutes the same pages 200 times as a check on that.",
        "",
        "| Arm | Answered | With >1 survivor | Error, real order | Error, order destroyed | Order effect (points) |",
        "|---|---|---|---|---|---|",
    ]
    for policy, r in a["arms"].items():
        lines_md.append(
            f"| {policy} | {r['answered']} | {r['several_survivors']} | "
            f"{r['error_first_percent']}% ({r['error_first_interval'][0]}–{r['error_first_interval'][1]}) | "
            f"{r['error_random_percent']}% ({r['error_random_interval'][0]}–{r['error_random_interval'][1]}) | "
            f"{r['order_effect_points']:+} ({r['order_effect_interval'][0]:+} to {r['order_effect_interval'][1]:+}) |")
    lines_md += ["", "A positive order effect means the real page order helps: the first surviving",
                 "row is cleaner than a random one.", "", "## What the words do and what the order does", ""]
    for key, c in a["contrasts"].items():
        lines_md.append(f"- **{key}**: {c['points']:+} points ({c['means'][0]}% vs {c['means'][1]}%) — {c['reading']}")
    lines_md += ["", "## Monte Carlo check", "",
                 "| Arm | Mean error over 200 permutations | Range | Exact expectation |", "|---|---|---|---|"]
    for policy, c in a["monte_carlo"].items():
        lines_md.append(f"| {policy} | {c['mean_error_percent']}% | {c['range'][0]}–{c['range'][1]}% | "
                        f"{a['arms'][policy]['error_random_percent']}% |")
    ag = out["annotator_agreement"]
    lines_md += ["", "## Annotator B", "",
                 f"The two runs label {ag['rows_labelled_differently']} of {ag['rows']} rows differently and "
                 f"{ag['rows_whose_error_verdict_differs']} of them differently on the error verdict, so the error",
                 "columns below are identical by agreement, not by a copied column.", "",
                 "| Arm | Error, real order | Error, order destroyed | Order effect |", "|---|---|---|---|"]
    for policy, r in out["annotators"]["B"]["arms"].items():
        lines_md.append(f"| {policy} | {r['error_first_percent']}% | {r['error_random_percent']}% | "
                        f"{r['order_effect_points']:+} |")
    lines_md.append("")
    (RESULTS / "heldout_order_permutation.md").write_text("\n".join(lines_md), encoding="utf-8")
    print(f"{len(queries)} answerable queries, {len(enzymes)} enzymes")
    for policy, r in a["arms"].items():
        print(f"  {policy}: {r['error_first_percent']}% real order, {r['error_random_percent']}% destroyed "
              f"({r['order_effect_points']:+} points, {r['several_survivors']} queries can differ)")


if __name__ == "__main__":
    main()
