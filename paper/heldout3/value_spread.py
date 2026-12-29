#!/usr/bin/env python3
"""How far apart are the values the filter and the resolver return? (post hoc)

WHY THIS EXISTS. The benchmark scores what a row DESCRIBES -- whose enzyme,
which compound, which preparation -- and never what it says. Two policies can
therefore tie on every measure in `benchmark.py` while returning constants
orders of magnitude apart, and the paper's practical advice ("take B5's words
and refuse when nothing is left") is advice about which NUMBER a modeller ends
up with. BRENDA lists the matching rows of a page in ascending order and the
keyword filters return the first row that survives their word list, so a filter
returns the smallest surviving value by construction, where the resolver takes
the median of the rows it judges best described. This script measures the gap.

It is POST HOC and descriptive: `PROTOCOL.md` registers no outcome about
values, and nothing here feeds a score. It reads `queries.csv` only -- the same
rows every arm returned -- and writes nothing.

Ratios are of the resolver's value to the filter's, over the answerable queries
where both answered with DIFFERENT rows and both values parse as positive
numbers; a ratio above 1 means the filter returned the smaller constant. The
geometric mean is the right average of ratios (the arithmetic mean of a ratio
and its reciprocal is never below 1, however symmetric the data).

    python3 paper/heldout3/value_spread.py [--data DIR] [--against B3|B5|B2]
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent


def ratios(data: Path, rival: str) -> dict:
    rows = [r for r in csv.DictReader((data / "queries.csv").open()) if r["kind"] == "answerable"]
    by = {(r["query_id"], r["policy"]): r for r in rows}
    out, higher, lower, same_value, skipped = [], 0, 0, 0, 0
    # BY QUANTITY (added 2026-12-29, after a referee pass). A ratio pooled over
    # Km, kcat and Ki cannot carry a conclusion about kcat alone: a smaller Km is
    # a tighter apparent affinity, not a slower enzyme, so the quantities do not
    # even point the same way as claims. Km is the majority of these pairs.
    per = {}
    for qid in sorted({r["query_id"] for r in rows}):
        a, c = by.get((qid, rival)), by.get((qid, "C"))
        if not (a and c and a["row_id"] and c["row_id"]):
            continue
        if a["row_id"] == c["row_id"]:
            continue
        try:
            va, vc = float(a["row_value"]), float(c["row_value"])
        except ValueError:
            skipped += 1
            continue
        if va <= 0 or vc <= 0:
            skipped += 1
            continue
        out.append(vc / va)
        higher += vc > va
        lower += vc < va
        same_value += vc == va
        q = per.setdefault(c["quantity"], {"ratios": [], "higher": 0, "lower": 0, "same_value": 0})
        q["ratios"].append(vc / va)
        q["higher"] += vc > va
        q["lower"] += vc < va
        q["same_value"] += vc == va
    logs = [math.log(x) for x in out]
    return {
        "status": "post hoc, descriptive; registered by no protocol",
        "against": rival,
        "queries_both_answered_with_different_rows": len(out) + skipped,
        "of_those_with_two_positive_numbers": len(out),
        "not_a_positive_number": skipped,
        "resolver_higher": higher,
        "resolver_lower": lower,
        "same_value_different_row": same_value,
        "geometric_mean_C_over_rival": round(math.exp(statistics.fmean(logs)), 3) if out else None,
        "median_C_over_rival": round(statistics.median(out), 3) if out else None,
        "smallest": round(min(out), 4) if out else None,
        "largest": round(max(out), 1) if out else None,
        "by_quantity": {
            name: {
                "pairs": len(q["ratios"]),
                "resolver_higher": q["higher"],
                "resolver_lower": q["lower"],
                "same_value_different_row": q["same_value"],
                "geometric_mean_C_over_rival":
                    round(math.exp(statistics.fmean(math.log(x) for x in q["ratios"])), 3),
            }
            for name, q in sorted(per.items(), key=lambda kv: -len(kv[1]["ratios"]))
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=HERE)
    ap.add_argument("--against", default="B3", choices=("B2", "B3", "B5"))
    ap.add_argument("--write", action="store_true",
                    help="also write value_spread.json, which make_numbers.py checks the "
                         "manuscript against (every arm, not only --against)")
    args = ap.parse_args()
    print(json.dumps(ratios(args.data, args.against), indent=2))
    if args.write:
        out = {r: ratios(args.data, r) for r in ("B2", "B3", "B5")}
        (args.data / "value_spread.json").write_text(json.dumps(out, indent=1) + "\n",
                                                     encoding="utf-8")
        print("wrote", args.data / "value_spread.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
