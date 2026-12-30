#!/usr/bin/env python3
"""Read a filled worksheet back and say what it does to the result.

    .venv/bin/python paper/adjudication/score_adjudicated.py packet/sample3/worksheet.tsv

Takes a worksheet whose four answer columns a person has filled in, joins it to
the key beside it, and reports four things:

  1. AGREEMENT with each AI annotator, overall and per row status, with
     Cohen's kappa on the error verdict. Raw agreement alone flatters a label
     set where nearly everything is usable, which is why kappa is here.

  2. WHAT THE HUMAN LABELS DO to the arms' error and usable counts, on the
     adjudicated rows only. This is not the paper's result: it is the result
     restricted to the rows a person checked, and it is reported as such.

  3. THE UNDECLARED-ERROR BOUND from the tier-2 rows -- those every annotator
     called plainly usable. If a person checks n of them against the papers and
     finds k wrong, that is the first direct measurement of the error the paper
     says it cannot see. With k = 0 the bound is the one-sided 95% rule of
     three, 3/n.

  4. WHAT IS STILL UNREAD: rows left blank, and rows whose paper the stored
     page did not name.

It changes no committed file and recomputes no published number. The paper's
own scorers (`benchmark.py score`, `score_heldout.py`) stay the authority for
the paper; this says what a human's reading would do to them.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import pathlib
import sys

#: A row status the paper's `is_error` counts as a wrong answer.
WRONG = ("variant", "allele", "tagged", "altered")
#: The three fields a label is made of.
FIELDS = ("organism_match", "compound_match", "row_status")
STATUSES = ("usable", "variant", "allele", "tagged", "isozyme", "altered", "computed", "unsure")


def read_tsv(path: pathlib.Path) -> list:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def is_error(label: dict) -> bool:
    """The paper's predicate, on whichever label is passed in."""
    return (label.get("organism_match") == "no"
            or label.get("compound_match") == "different"
            or label.get("row_status") in WRONG)


def is_usable(label: dict) -> bool:
    """The paper's companion predicate: exactly ("yes", "same", "usable")."""
    return (label.get("organism_match") == "yes"
            and label.get("compound_match") == "same"
            and label.get("row_status") == "usable")


#: The bands of REVISION_RULE.md, as (upper bound on d, name, what it forces).
#: The file and this tuple are held together by Tests/test_adjudication_packet.py,
#: so a threshold cannot be edited in one place alone -- which is the mechanical
#: half of that file's rule "no threshold moves after the fact".
BANDS = (
    (0.05, "A", "the published rates stand; report d, kappa and the tier-2 bound"),
    (0.15, "B", "recompute every rate on the adjudicated rows and report it beside the registered one"),
    (0.30, "C", "demote the AI-labelled rates to a sensitivity analysis; narrow the title to the subsample"),
    (1.01, "D", "the labelling is not fit for purpose: withdraw the rates, publish the benchmark and the disagreement"),
)


def band(d: float) -> tuple:
    """The band a disagreement rate falls in. Boundaries are closed below, so
    d = 0.15 exactly is band C, not B: the rule says there is no rounding
    toward the band the author would prefer."""
    for upper, name, forces in BANDS:
        if d < upper:
            return name, forces
    return BANDS[-1][1], BANDS[-1][2]


def kappa(pairs: list) -> float:
    """Cohen's kappa on a binary verdict. nan when one rater never varies."""
    if not pairs:
        return float("nan")
    n = len(pairs)
    agree = sum(1 for a, b in pairs if a == b) / n
    pa = sum(1 for a, _ in pairs if a) / n
    pb = sum(1 for _, b in pairs if b) / n
    chance = pa * pb + (1 - pa) * (1 - pb)
    return float("nan") if chance == 1 else (agree - chance) / (1 - chance)


def filled(row: dict) -> bool:
    """A row counts as adjudicated once all three label fields are filled."""
    return all((row.get(f) or "").strip() for f in FIELDS)


def rule_of_three(n: int, k: int) -> str:
    """The one-sided 95% upper bound a clean run of n earns."""
    if n == 0:
        return "no rows checked, so no bound"
    if k == 0:
        return f"0 of {n} wrong: 95% upper bound {100 * 3 / n:.1f}% (rule of three)"
    p = k / n
    se = math.sqrt(p * (1 - p) / n)
    return (f"{k} of {n} wrong: {100 * p:.1f}% "
            f"(normal-approximation 95% interval "
            f"{100 * max(0, p - 1.96 * se):.1f}-{100 * min(1, p + 1.96 * se):.1f}%)")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("worksheet", help="a worksheet.tsv with its answer columns filled in")
    ap.add_argument("--key", help="the key.tsv beside it (default: key.tsv in the same folder)")
    ap.add_argument("--json", help="also write the report here")
    args = ap.parse_args()

    sheet_path = pathlib.Path(args.worksheet)
    key_path = pathlib.Path(args.key) if args.key else sheet_path.parent / "key.tsv"
    if not sheet_path.exists():
        print(f"no worksheet at {sheet_path}", file=sys.stderr)
        return 2
    if not key_path.exists():
        print(f"no key at {key_path}", file=sys.stderr)
        return 2

    sheet = {r["id"]: r for r in read_tsv(sheet_path)}
    key = {r["id"]: r for r in read_tsv(key_path)}
    done = [i for i in sheet if filled(sheet[i])]
    blank = [i for i in sheet if i not in set(done)]

    report: dict = {"worksheet": str(sheet_path), "rows": len(sheet),
                    "adjudicated": len(done), "left_blank": len(blank)}
    print(f"{sheet_path}: {len(done)} of {len(sheet)} rows adjudicated\n")
    if not done:
        print("Nothing to score yet. Fill in organism_match, compound_match and row_status.")
        return 0

    # 1. Agreement with each AI annotator.
    report["agreement"] = {}
    for who in ("A", "B"):
        have = [i for i in done if (key.get(i, {}).get(f"{who}_status") or "").strip()]
        if not have:
            continue
        ai = {i: {"organism_match": key[i][f"{who}_organism"],
                  "compound_match": key[i][f"{who}_compound"],
                  "row_status": key[i][f"{who}_status"]} for i in have}
        same_all = sum(1 for i in have if all(sheet[i][f] == ai[i][f] for f in FIELDS))
        same_err = sum(1 for i in have if is_error(sheet[i]) == is_error(ai[i]))
        k = kappa([(is_error(sheet[i]), is_error(ai[i])) for i in have])
        block = {"rows": len(have), "same_three_labels": same_all,
                 "same_error_verdict": same_err, "kappa_error_verdict": None if k != k else round(k, 3),
                 "ai_wrong_human_right": sum(1 for i in have
                                             if is_error(ai[i]) and not is_error(sheet[i])),
                 "ai_right_human_wrong": sum(1 for i in have
                                             if not is_error(ai[i]) and is_error(sheet[i]))}
        report["agreement"][who] = block
        print(f"Against annotator {who} ({len(have)} rows): "
              f"all three labels {same_all}, error verdict {same_err}, "
              f"kappa {'n/a' if k != k else f'{k:.3f}'}")
        print(f"  the annotator called wrong and the human did not: {block['ai_wrong_human_right']}")
        print(f"  the human called wrong and the annotator did not: {block['ai_right_human_wrong']}")

    # Per-status confusion against A, which carries every primary result.
    conf: dict = {}
    for i in done:
        a = (key.get(i, {}).get("A_status") or "").strip()
        if a:
            conf.setdefault(a, {}).setdefault(sheet[i]["row_status"], 0)
            conf[a][sheet[i]["row_status"]] += 1
    if conf:
        report["annotator_A_status_confusion"] = conf
        print("\nAnnotator A's status (rows) against the human's:")
        for a in sorted(conf, key=lambda s: -sum(conf[s].values())):
            got = ", ".join(f"{h} {n}" for h, n in sorted(conf[a].items(), key=lambda kv: -kv[1]))
            print(f"  A said {a:9} -> {got}")

    # 2. What the human labels do to the arms, on these rows only.
    arms: dict = {}
    for i in done:
        for arm in (key.get(i, {}).get("returned_by") or "").split():
            slot = arms.setdefault(arm, {"rows": 0, "human_wrong": 0, "human_usable": 0,
                                         "A_wrong": 0, "A_usable": 0})
            slot["rows"] += 1
            slot["human_wrong"] += is_error(sheet[i])
            slot["human_usable"] += is_usable(sheet[i])
            a = {"organism_match": key[i].get("A_organism", ""),
                 "compound_match": key[i].get("A_compound", ""),
                 "row_status": key[i].get("A_status", "")}
            slot["A_wrong"] += is_error(a)
            slot["A_usable"] += is_usable(a)
    if arms:
        report["arms_on_adjudicated_rows"] = arms
        print("\nOn the adjudicated rows only -- NOT the paper's rates, which run over")
        print("every query the arm answered:")
        print(f"  {'arm':5} {'rows':>5} {'wrong (human)':>14} {'wrong (A)':>10} "
              f"{'usable (human)':>15} {'usable (A)':>11}")
        for arm in sorted(arms):
            s = arms[arm]
            print(f"  {arm:5} {s['rows']:5} {s['human_wrong']:14} {s['A_wrong']:10} "
                  f"{s['human_usable']:15} {s['A_usable']:11}")

    # 3. The undeclared-error bound, from the rows every annotator called usable.
    tier1 = [i for i in done if key.get(i, {}).get("tier") == "decides a score"]
    tier2 = [i for i in done if key.get(i, {}).get("tier") == "labelled usable"]
    undeclared = [i for i in tier2 if is_error(sheet[i])]
    report["undeclared_error"] = {"checked": len(tier2), "wrong": len(undeclared),
                                 "rows": sorted(undeclared),
                                 "statement": rule_of_three(len(tier2), len(undeclared))}
    print("\nUndeclared error -- rows every annotator called plainly usable:")
    print(f"  {rule_of_three(len(tier2), len(undeclared))}")
    if undeclared:
        print("  " + ", ".join(sorted(undeclared)[:12]))
        print("  These are the rows the paper's scores count as right and a person did not.")

    # 3b. The band, and what REVISION_RULE.md says it forces. Printed rather
    # than chosen: the rule was committed before any row was read, and the point
    # of printing it here is that the author does not get to pick afterwards.
    report["bands"] = {}
    print("\n" + "=" * 72)
    print("REVISION RULE -- what this adjudication forces (paper/adjudication/REVISION_RULE.md)")
    worst = None
    for name, rows in (("tier 1", tier1), ("tier 2", tier2)):
        have = [i for i in rows if i in ai]   # rows already filled; need an AI label to compare
        if not have:
            print(f"  {name}: no rows adjudicated yet")
            continue
        wrong = sum(is_error(sheet[i]) != is_error(ai[i]) for i in have)
        d = wrong / len(have)
        which, forces = band(d)
        report["bands"][name] = {"adjudicated": len(have), "error_verdict_differs": wrong,
                                 "d": round(d, 4), "band": which, "forces": forces}
        print(f"  {name}: d = {wrong}/{len(have)} = {100 * d:.1f}%  ->  band {which}")
        if worst is None or which > worst:
            worst = which
    if worst:
        forces = next(f for _, n, f in BANDS if n == worst)
        report["bands"]["governing"] = {"band": worst, "forces": forces}
        print(f"\n  The worse band governs: band {worst}.")
        print(f"  {forces}.")
        if worst == "D":
            print("  This is a withdrawal of the result, not a reframing of it.")

    # 4. What is still unread.
    no_paper = [i for i in sheet if not (sheet[i].get("citation") or "").strip()]
    unread = [i for i in done if "paper read" not in (sheet[i].get("note") or "").lower()]
    report["unread"] = {"left_blank": len(blank), "no_citation_in_the_stored_page": len(no_paper),
                        "adjudicated_without_reading_the_paper": len(unread)}
    print(f"\nStill open: {len(blank)} rows blank; {len(no_paper)} rows whose paper the stored")
    print(f"page did not name; {len(unread)} of the {len(done)} adjudicated rows carry no")
    print('"paper read" note, so they were judged from the commentary alone -- which is')
    print("what the AI annotator did, and so is not independent evidence about it.")

    if args.json:
        pathlib.Path(args.json).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"\nwritten to {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
