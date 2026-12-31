#!/usr/bin/env python3
"""Write NUMBERS.md: the source of every result number printed in main.tex.

    .venv/bin/python paper/manuscript/make_numbers.py

Each entry names a file and a key. The value is read from the file, formatted
as the manuscript prints it, and must occur in main.tex; the script stops if
one does not. Numbers read by a person from a text file are listed apart.
"""
from __future__ import annotations

import collections
import csv
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"
TEX = " ".join((HERE / "main.tex").read_text(encoding="utf-8").split())
FOLLOW, SUMMARY = "heldout_followup.json", "heldout_summary.json"
DATA = {n: json.loads((RESULTS / n).read_text(encoding="utf-8")) for n in
        (FOLLOW, SUMMARY, "heldout_page_enumeration.json", "heldout_run_meta.json", "devset_summary.json",
         "heldout_keyword_baselines.json", "ablation.json")}
POLICIES = ("B1", "B2", "B3", "B5", "C")
LINES: list[str] = []
MISSING: list[str] = []


def one(x: float) -> str:
    return ("$-$" if round(x, 1) < 0 else "") + f"{abs(x):.1f}"


def get(name: str, key: str):
    x = DATA[name]
    for part in key.split("/"):
        x = x[int(part)] if isinstance(x, list) else x[part]
    return x


def add(where: str, name: str, key: str, form=str, text: str = "{}") -> None:
    """text: words around the number in main.tex, with {} for the value."""
    printed = form(get(name, key))
    if " ".join(text.replace("{}", printed).split()) not in TEX:
        MISSING.append(f"{where}: {text.replace('{}', printed)}   [{key}]")
    LINES.append(f"| {where} | {printed.replace('$-$', '-').replace('--', ' to ')} | `paper/results/{name}` | {key} |")


def row(where: str, label: str, name: str, key: str, form, columns) -> None:
    """A table row: the printed row must hold all the values in order."""
    values = [form(get(name, key.replace("*", c))) for c in columns]
    if " ".join((label + " & " + " & ".join(values) + r" \\").split()) not in TEX:
        MISSING.append(f"{where}: {label} {values}")
    LINES.append(f"| {where}, {label.replace(chr(92) + 'quad ', '').replace(chr(92), '')} | "
                 f"{'; '.join(values).replace('$-$', '-').replace('--', ' to ')} | `paper/results/{name}` | {key} (* = {', '.join(columns)}) |")


count = lambda r: f"{r['k']}/{r['n']}"
span = lambda r: f"{r[0]:.1f}--{r[1]:.1f}"
to = lambda r: f"{one(r[0])} to {one(r[1])}"
pair = lambda r: f"{r[0]}/{r[1]}"


def third() -> None:
    """Section 5.7 and Table 6: every number from paper/heldout3."""
    s = json.loads((HERE.parent / "heldout3" / "summary.json").read_text(encoding="utf-8"))
    A, B = s["analyses"]["primary: annotator A"], s["analyses"]["annotator B"]
    six = ("B2", "B3", "B5", "C", "C+", "C++")
    two = lambda x: ("$-$" if x < 0 else "") + f"{abs(x):.2f}"
    ends = lambda r: f"{two(r[0])} to {two(r[1])}"
    words = lambda r: (f"${r[0]:.2f}$" if r[0] < 0 else f"{r[0]:.2f}") + f" to {r[1]:.2f}"

    def check(text: str, key: str) -> None:
        if " ".join(text.split()) not in TEX:
            MISSING.append(f"third sample: {text}   [{key}]")
        LINES.append(f"| Third sample | {text.replace('$', '').replace(chr(92), '')} | `paper/heldout3/summary.json` | {key} |")

    P, key = A["policies"], "analyses/primary: annotator A/"
    check("Answered & " + " & ".join(str(P[p]["answered"]) for p in six) + r" \\", key + "policies/*/answered")
    check(r"\textbf{Wrong} & " + " & ".join(str(P[p]["wrong"]) for p in six) + r" \\", key + "policies/*/wrong")
    check(r"\quad percent & " + " & ".join(two(P[p]["wrong_per_query"]) for p in six) + r" \\", key + "policies/*/wrong_per_query")
    check(r"\quad cluster 95\% & " + " & ".join("{:.2f}--{:.2f}".format(*P[p]["wrong_per_query_95"]) for p in six) + r" \\",
          key + "policies/*/wrong_per_query_95")
    check("Usable, percent & " + " & ".join(two(P[p]["usable_per_query"]) for p in six) + r" \\", key + "policies/*/usable_per_query")
    check("Enzymes with an error, of 80 & " + " & ".join(str(P[p]["enzymes_with_an_error"]) for p in six) + r" \\",
          key + "policies/*/enzymes_with_an_error")
    d = {p: A["C_minus_" + p] for p in ("B2", "B3", "B5", "C+", "C++")}
    check(f"{two(d['B2']['wrong_per_query'])} & {two(d['B3']['wrong_per_query'])} & {two(d['B5']['wrong_per_query'])} & & "
          f"\\textbf{{{two(d['C+']['wrong_per_query'])}}} & {two(d['C++']['wrong_per_query'])}", key + "C_minus_*/wrong_per_query")
    check(f"{ends(d['B2']['wrong_per_query_95'])} & {ends(d['B3']['wrong_per_query_95'])} & {ends(d['B5']['wrong_per_query_95'])} & & "
          f"\\textbf{{{ends(d['C+']['wrong_per_query_95'])}}} & {ends(d['C++']['wrong_per_query_95'])}", key + "C_minus_*/wrong_per_query_95")
    check(" & ".join(two(d[p]["usable_per_query"]) for p in ("B2", "B3", "B5")) + " & & "
          + " & ".join(two(d[p]["usable_per_query"]) for p in ("C+", "C++")), key + "C_minus_*/usable_per_query")
    check(" & ".join(ends(d[p]["usable_per_query_95"]) for p in ("B2", "B3", "B5")) + " & & "
          + " & ".join(ends(d[p]["usable_per_query_95"]) for p in ("C+", "C++")), key + "C_minus_*/usable_per_query_95")
    check(" & ".join(two(d[p]["wrong_both_answered"]) for p in ("B2", "B3", "B5")) + " & & "
          + " & ".join(two(d[p]["wrong_both_answered"]) for p in ("C+", "C++")), key + "C_minus_*/wrong_both_answered")
    check(" & ".join(ends(d[p]["wrong_both_answered_95"]) for p in ("B2", "B3", "B5")) + " & & "
          + " & ".join(ends(d[p]["wrong_both_answered_95"]) for p in ("C+", "C++")), key + "C_minus_*/wrong_both_answered_95")
    w = s["altered_withheld"]
    status = w["C+_status_annotator_A"]
    if set(status) != {"tagged"} or status.get("tagged") != w["queries"]:
        MISSING.append(f"third sample: the withheld rows are no longer all tagged: {status}   [altered_withheld]")
    check(f"The rule withheld {w['queries']} of {A['queries']} answers. C+ returned all four, and the annotator called all four "
          f"{next(iter(status))}", "altered_withheld")
    check(f"the difference is {two(d['C+']['wrong_per_query'])} points of wrong answers per query "
          f"({ends(d['C+']['wrong_per_query_95'])}) with usable answers unchanged, "
          f"{two(d['C+']['usable_per_query'])} ({words(d['C+']['usable_per_query_95'])})", key + "C_minus_C+")
    check(f"Annotator B gives the same {B['policies']['C']['wrong']} and {B['policies']['C+']['wrong']}", "analyses/annotator B")
    u = s["undisclosed_errors"]["annotator A"]
    check(f"number {u['C']['undisclosed']} either way, a difference of {u['C_minus_C+']['points']:.2f} points "
          f"({words(u['C_minus_C+']['cluster_bootstrap_95'])})", "undisclosed_errors/annotator A/C_minus_C+")
    t = s["analyses"]["A, tagged counted as usable"]
    check(f"C and C+ are wrong on {t['policies']['C']['wrong']} queries each and C+ answers "
          f"{abs(t['C_minus_C+']['usable_per_query']):.2f} points more usefully "
          f"({ends(t['C_minus_C+']['usable_per_query_95'])} for C minus C+ on usable answers)",
          "analyses/A, tagged counted as usable/C_minus_C+")
    k = s["error_classes_annotator_A"]["C"]
    check(f"Of C's {P['C']['wrong']} remaining errors, {k['altered']} are rows the annotator calls altered, {k['variant']} a variant "
          f"and {k['wrong compound']} a wrong compound", "error_classes_annotator_A/C")
    pr = s["primary_reading"]
    check(f"in {pr['resamples_exactly_zero'] * 100:.2f}\\% of the {s['draws']:,} resamples no enzyme carrying one of "
          f"the four is drawn", "primary_reading/resamples_exactly_zero")
    check(f"the result is ``{pr['reading']}''", "primary_reading/reading")
    cl = pr["clustering"]
    check(f"The four queries lie in {cl['enzymes_the_difference_falls_in']} of the {cl['of_enzymes']} enzymes "
          f"(EC {', '.join(cl['which_enzymes'][:-1])} and {cl['which_enzymes'][-1]})",
          "primary_reading/clustering/which_enzymes")
    check(f"{cl['chance_a_resample_draws_none_of_them'] * 100:.1f}\\% for "
          f"{cl['enzymes_the_difference_falls_in']} of {cl['of_enzymes']}", "primary_reading/clustering")
    one_flag = A["C+_minus_C++"]
    check(f"C+ minus C++ is {two(one_flag['wrong_per_query'])} points ({ends(one_flag['wrong_per_query_95'])})",
          key + "C+_minus_C++/wrong_per_query")
    sr = s["same_row_where_both_answered"]
    check(f"all {d['C++']['only_this_wrong']} queries where C and C++ differ are C refusals, and on the "
          f"{sr['C++']['both_answered']} both answered they return the same row {sr['C++']['same_row']} times",
          "same_row_where_both_answered/C++")
    check(f"the same row on {sr['C+']['same_row']} of {sr['C+']['both_answered']}", "same_row_where_both_answered/C+")
    check(f"the two arms return different rows on {sr['B5']['different_row']} of the {sr['B5']['both_answered']} both answered",
          "same_row_where_both_answered/B5")
    check(f"Undisclosed errors are {u['C++']['undisclosed']} either way", "undisclosed_errors/annotator A/C++")
    check(f"from 41, 11 and 6, and 6 under B5, with {P['C']['errors_on_the_worst_enzyme']['errors']} of Caterva's "
          f"{P['C']['wrong']} errors on one EC number, {P['C']['errors_on_the_worst_enzyme']['ec']}",
          key + "policies/C/errors_on_the_worst_enzyme")
    check(f"the rule withheld {w['queries']} answers that were wrong and cost no coverage at all", "altered_withheld")
    check(f"here the difference is {two(d['B5']['wrong_per_query'])} points ({words(d['B5']['wrong_per_query_95'])}), and "
          f"{two(d['B3']['wrong_per_query'])} ({words(d['B3']['wrong_per_query_95'])}) against B3", key + "C_minus_B3, C_minus_B5")
    many = s["analyses"]["A, queries with several matching rows"]
    check(f"B2 was wrong on {P['B2']['wrong_per_query']:.2f}\\% of queries and on {many['policies']['B2']['wrong_per_query']:.1f}\\% "
          f"of the {many['queries']} with several matching rows", "analyses/A, queries with several matching rows")
    check(f"C++, which also admits laboratory mutants, was wrong on {P['C++']['wrong']} queries, "
          f"{abs(d['C++']['wrong_per_query']):.2f} points more than C ({ends(d['C++']['wrong_per_query_95'])} for C minus it)",
          key + "C_minus_C++")
    check(f"Every arm refused all {s['unanswerable']['C']['queries']} unanswerable queries", "unanswerable")
    check("Wrong only under C, both answered & "
          + " & ".join(str(d[p]["only_C_wrong_both_answered"]) if p in d else "---" for p in six) + r" \\",
          key + "C_minus_*/only_C_wrong_both_answered")
    check("Wrong only under this arm, both answered & "
          + " & ".join(str(d[p]["only_this_wrong_both_answered"]) if p in d else "---" for p in six) + r" \\",
          key + "C_minus_*/only_this_wrong_both_answered")
    check("Wrong only under this arm, all queries & "
          + " & ".join(str(d[p]["only_this_wrong"]) if p in d else "---" for p in six) + r" \\",
          key + "C_minus_*/only_this_wrong")
    # The prose must use the both-answered pair. An earlier version of this
    # check built the sentence from only_this_wrong, so it confirmed a sentence
    # that read the all-queries counts as the both-answered ones.
    check(f"C alone is wrong on {d['B5']['only_C_wrong_both_answered']} and B5 alone on "
          f"{d['B5']['only_this_wrong_both_answered']}; against B3, {d['B3']['only_C_wrong_both_answered']} and "
          f"{d['B3']['only_this_wrong_both_answered']}; against B2, {d['B2']['only_C_wrong_both_answered']} and "
          f"{d['B2']['only_this_wrong_both_answered']}",
          key + "C_minus_*/only_*_wrong_both_answered")
    check(f"the rivals' counts are larger -- {d['B5']['only_this_wrong']}, {d['B3']['only_this_wrong']} and "
          f"{d['B2']['only_this_wrong']} --", key + "C_minus_*/only_this_wrong")
    e = s["error_predicate"]
    check(f"the organism clause fires on none of the {e['rows_labelled']} labelled rows and the compound clause on one"
          if e["organism_no"] == 0 and e["compound_different"] == 1 else "THE ERROR PREDICATE HAS CHANGED",
          "error_predicate")
    alt = s["analyses"]["A, altered assays counted as usable (post hoc)"]["policies"]
    check(f"C is wrong on {alt['C']['wrong']} queries of {A['queries']} ({alt['C']['wrong_per_query']:.2f}\\%), "
          f"B5 on {alt['B5']['wrong']}, B3 on {alt['B3']['wrong']} and B2 on {alt['B2']['wrong']}",
          "analyses/A, altered assays counted as usable (post hoc)")
    v = json.loads((HERE.parent / "heldout3" / "value_spread.json").read_text(encoding="utf-8"))
    b3, b5 = v["B3"], v["B5"]
    check(f"different rows on {b3['queries_both_answered_with_different_rows']} of the "
          f"{s['same_row_where_both_answered']['B3']['both_answered']} queries both answered, and on the "
          f"{b3['of_those_with_two_positive_numbers']} of those where both values parse the resolver's is the higher in "
          f"{b3['resolver_higher']}, the lower in {b3['resolver_lower']} and the same number from a different row in "
          f"{b3['same_value_different_row']} -- {b3['geometric_mean_C_over_rival']:.2f}-fold higher in geometric mean "
          f"(median {b3['median_C_over_rival']:.2f}; the extremes are {b3['smallest']}-fold and "
          f"{b3['largest']:.0f}-fold)", "value_spread.json/B3")
    check(f"the differing queries are {b5['queries_both_answered_with_different_rows']}, of which "
          f"{b5['of_those_with_two_positive_numbers']} parse: {b5['resolver_higher']} higher, {b5['resolver_lower']} lower, "
          f"{b5['same_value_different_row']} equal, geometric mean {b5['geometric_mean_C_over_rival']:.2f}",
          "value_spread.json/B5")
    k = b5["by_quantity"]["kcat"]
    check(f"against B5 there are {k['pairs']} of them, the resolver's value higher in {k['resolver_higher']} and lower in "
          f"{k['resolver_lower']}, {k['geometric_mean_C_over_rival']:.2f}-fold in geometric mean",
          "value_spread.json/B5/by_quantity/kcat")
    # Section 7: the median variant of each keyword filter (post hoc).
    mb = json.loads((RESULTS / "heldout_median_baselines.json").read_text(encoding="utf-8"))
    sh5, sh2 = mb["value_shift"]["B5"], mb["value_shift"]["B2"]
    mA = mb["errors_over_queries_asked"]["annotator_A"]
    check(f"Under B5's words the two variants return different rows on {sh5['different_row']} of "
          f"{sh5['answered']} answered queries, and on all {sh5['both_values_parse']} both values parse: the median "
          f"is higher in {sh5['median_is_higher']} and equal in {sh5['same_value']}, never lower, "
          f"{sh5['geometric_mean_ratio']:.2f}-fold higher in geometric mean (median {sh5['median_ratio']:.2f}-fold",
          "heldout_median_baselines.json/value_shift/B5")
    check(f"B2 differs on {sh2['different_row']} of {sh2['answered']}, higher in {sh2['median_is_higher']} and equal "
          f"in {sh2['same_value']}, {sh2['geometric_mean_ratio']:.2f}-fold in geometric mean",
          "heldout_median_baselines.json/value_shift/B2")
    a5, m5 = mb["annotators"]["A"]["B5-first"], mb["annotators"]["A"]["B5-median"]
    a3, m3 = mb["annotators"]["A"]["B3-first"], mb["annotators"]["A"]["B3-median"]
    check(f"Under B5's words the error count rises from {a5['errors']} of {a5['answered']} to {m5['errors']} "
          f"({a5['error_percent']:.1f}\\% to {m5['error_percent']:.1f}\\%); under B3's, from {a3['errors']} of "
          f"{a3['answered']} to {m3['errors']} ({a3['error_percent']:.1f}\\% to {m3['error_percent']:.1f}\\%)",
          "heldout_median_baselines.json/annotators/A")
    assert m5["error_classes"]["altered"] - a5["error_classes"]["altered"] == m5["errors"] - a5["errors"], \
        "the added B5-median errors are no longer all altered rows"
    assert m3["error_classes"]["altered"] - a3["error_classes"]["altered"] == m3["errors"] - a3["errors"], \
        "the added B3-median errors are no longer all altered rows"
    check("Errors over queries \\emph{asked} & "
          + " & ".join(f"{mA[a]['errors']}/{mA[a]['asked']}" for a in ("B1", "B2", "B3", "B5", "C")),
          "heldout_median_baselines.json/errors_over_queries_asked")
    # Section 7: the order-permutation control. Every figure in that paragraph
    # is read back out of the JSON the script writes, so the paragraph cannot
    # drift from the experiment -- which matters more here than elsewhere,
    # because this paragraph corrects an earlier claim of this same section.
    # The cross-curation comparison against SABIO-RK. Read back out of the
    # JSON the comparison writes, because this subsection makes the paper's
    # rates lower bounds and so is the last place a stale number may sit.
    gt = json.loads((HERE.parent / "results" / "ground_truth_sabiork.json").read_text(encoding="utf-8"))
    check(f"the 1077 adjudication rows, SABIO-RK holds {gt['papers_also_in_sabiork']}", "sabiork/papers held")
    check(f"so {gt['counts']['indeterminate: mixed']} rows are recorded indeterminate", "sabiork/indeterminate")
    check(f"That leaves {gt['compared']} rows, from {gt['papers_compared']} papers", "sabiork/comparable")
    check(f"disagree on {gt['disagreements']} of the {gt['compared']} rows, which is "
          f"{gt['d'] * 100:.1f}\\%, and on {gt['papers_disagreeing']} of the {gt['papers_compared']} papers,\n"
          f"which is {gt['d_by_paper'] * 100:.1f}\\%", "sabiork/disagreement rates")
    check(f"All {gt['disagreements']} disagreements run the same way", "sabiork/direction")

    # --- The adjudication packet's PubMed coverage.
    # This one was printed as "about nine in ten" and was really 77%. Nobody had
    # counted it; it was an estimate that hardened into a figure. Counted here
    # from the packet itself so it cannot drift again, because the number decides
    # how much of the packet an adjudicator can actually check against a paper
    # rather than against the commentary the labels already came from.
    import csv as _csv
    linked = total = 0
    for _s in (1, 2, 3):
        ws = HERE.parent / f"adjudication/packet/sample{_s}/worksheet.tsv"
        for row in _csv.DictReader(ws.open(), delimiter="\t"):
            total += 1
            if row.get("pubmed_url", "").strip():
                linked += 1
    check(f"for {linked} of the {total}, the paper it came from and a PubMed link",
          "adjudication/linked")
    check(f"The {total - linked} without one can be read only against the same commentary",
          "adjudication/unlinked")

    # --- The equivalence bound printed in the abstract and the Discussion.
    # The bound is the LOWEST lower end across the primary C-minus-rival intervals:
    # an advantage larger than that is not consistent with the sample that gave it.
    # Computed here rather than typed, so a re-run of either benchmark moves it.
    s2 = json.loads((HERE.parent / "heldout2/summary.json").read_text())["analyses"]["primary: annotator A"]
    s3 = json.loads((HERE.parent / "heldout3/summary.json").read_text())["analyses"]["primary: annotator A"]
    b3_lows = [-0.6, s2["C_minus_B3"]["wrong_per_query_95"][0], s3["C_minus_B3"]["wrong_per_query_95"][0]]
    b5_lows = [s2["C_minus_B5"]["wrong_per_query_95"][0], s3["C_minus_B5"]["wrong_per_query_95"][0]]
    check(f"caps any advantage at {abs(min(b3_lows)):.2f} percentage points", "equivalence/abstract")
    check(f"caps any advantage at {abs(min(b3_lows)):.2f} points against the one-line filter and "
          f"{abs(min(b5_lows)):.2f} points against", "equivalence/discussion")
    # The abstract states the same figures in its own words, so it needs its own
    # check: the Results wording above would pass while the abstract drifted.
    # Rewritten for the 250-word CBAC abstract, which gives the row figures only.
    check(f"{gt['disagreements']} of {gt['compared']} comparable rows ({gt['d'] * 100:.1f}\\%) "
          f"were mutant or tagged", "sabiork/abstract")

    # The label provenance, from the file the generator writes. Every one of
    # these is a fact about this repository rather than about an experiment, so
    # a drift here means the Methods paragraph and the files disagree, which is
    # exactly the failure the provenance record exists to prevent.
    mp = json.loads((HERE.parent / "results" / "model_provenance.json").read_text(encoding="utf-8"))
    words = {name: entry["prompt_words"] for name, entry in mp["samples"].items()}
    check(f"a {words['sample1']}-word prompt given on 24 December 2026", "model_provenance/sample1 prompt")
    check(f"for the second {words['sample2']} words on 26 December", "model_provenance/sample2 prompt")
    check(f"for the third {words['sample3']} words on 27 December", "model_provenance/sample3 prompt")
    agree, differing = {}, 0
    for name, entry in mp["samples"].items():
        a = entry.get("agreement_A_vs_B")
        if not a:
            continue
        rows = a["rows_in_both"]
        # Rows differing on ANY field, not the sum over fields: a row that
        # differed on two fields would be counted twice by a sum, and the
        # manuscript says "26 rows in total", not 26 field-disagreements.
        differ = len({r["id"] for r in a["differing_rows"]})
        agree[name] = (rows - differ, rows)
        differing += differ
    check(f"agreed on all fields in {agree['sample1'][0]} of {agree['sample1'][1]} tasks here, in "
          f"{agree['sample2'][0]} of {agree['sample2'][1]} on the second sample and in "
          f"{agree['sample3'][0]} of {agree['sample3'][1]} on the third", "model_provenance/agreement")
    check(f"all three, {differing} rows in total", "model_provenance/total disagreements")

    op = json.loads((HERE.parent / "results" / "heldout_order_permutation.json").read_text(encoding="utf-8"))
    arms = op["annotators"]["A"]["arms"]
    mc = op["annotators"]["A"]["monte_carlo"]
    con = op["annotators"]["A"]["contrasts"]
    check(f"B2's error rate goes from {arms['B2']['error_first_percent']}\\% to "
          f"{arms['B2']['error_random_percent']}\\%", "order_permutation/B2")
    check(f"B3's from {arms['B3']['error_first_percent']}\\% to "
          f"{arms['B3']['error_random_percent']}\\%", "order_permutation/B3")
    check(f"B5's from {arms['B5']['error_first_percent']:.2f}\\% to "
          f"{arms['B5']['error_random_percent']}\\%", "order_permutation/B5")
    check(f"gives {mc['B2']['mean_error_percent']}\\%, {mc['B3']['mean_error_percent']}\\% and "
          f"{mc['B5']['mean_error_percent']}\\% in the mean", "order_permutation/monte carlo")
    for arm, text in (("B3", "worth $+{p}$ points to B3 (${lo}$ to {hi})"),
                      ("B5", "$+{p}$ to B5 (${lo}$ to {hi})")):
        r = arms[arm]
        check(text.format(p=r["order_effect_points"], lo=r["order_effect_interval"][0],
                          hi=r["order_effect_interval"][1]), f"order_permutation/{arm} effect")
    r = arms["B2"]
    check(f"it is worth ${r['order_effect_points']}$ to B2 (${r['order_effect_interval'][0]}$ to "
          f"{r['order_effect_interval'][1]})", "order_permutation/B2 effect")
    check(f"worth {con['B2 first - B5 first']['points']} points on the real page order",
          "order_permutation/words, real order")
    check(f"and {con['B2 random - B5 random']['points']} with the order destroyed",
          "order_permutation/words, order destroyed")

    # Limitations: the adjudication packet's own counts.
    pk = json.loads((HERE.parent / "adjudication" / "packet" / "packet.json").read_text(encoding="utf-8"))
    tiers = {t: sum(b["tiers"].get(t, 0) for b in pk["samples"]) for t in
             ("decides a score", "labelled usable", "annotator A audit")}
    check(f"in \\src{{paper/adjudication/}}: {pk['total_rows']} of them", "packet.json/total_rows")
    check(f"{tiers['decides a score']} decide a score", "packet.json/tiers/decides a score")
    check(f"{tiers['labelled usable']} are rows every annotator called plainly usable",
          "packet.json/tiers/labelled usable")
    check(f"The remaining {tiers['annotator A audit']} audit annotator A",
          "packet.json/tiers/annotator A audit")
    g = s["agreement"]
    check(f"the same error verdict on {g['same_error_verdict']} of {g['rows']} rows and the same three labels on {g['same_three_labels']}",
          "agreement")


def second() -> None:
    """Section 5.6 and Table 5: every number from paper/heldout2."""
    folder = HERE.parent / "heldout2"
    s = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    post = json.loads((folder / "posthoc.json").read_text(encoding="utf-8"))
    main_, b = s["analyses"]["primary: annotator A"], s["analyses"]["annotator B"]
    four = ("B2", "B3", "B5", "C")
    two = lambda x: ("$-$" if x < 0 else "") + f"{abs(x):.2f}"
    math = lambda x: ("$-" if x < 0 else "$+") + f"{abs(x):.2f}$"
    ends = lambda r: f"{two(r[0])} to {two(r[1])}"
    words = lambda r: (f"${r[0]:.2f}$" if r[0] < 0 else f"{r[0]:.2f}") + f" to {r[1]:.2f}"

    def check(text: str, key: str, file: str = "summary.json") -> None:
        if " ".join(text.split()) not in TEX:
            MISSING.append(f"second sample: {text}   [{key}]")
        LINES.append(f"| Second sample | {text.replace('$', '').replace(chr(92), '')} | `paper/heldout2/{file}` | {key} |")

    P, key = main_["policies"], "analyses/primary: annotator A/"
    check("Answered & " + " & ".join(str(P[p]["answered"]) for p in four) + r" \\", key + "policies/*/answered")
    check(r"\textbf{Wrong} & " + " & ".join(str(P[p]["wrong"]) for p in four) + r" \\", key + "policies/*/wrong")
    check(r"\quad percent & " + " & ".join(two(P[p]["wrong_per_query"]) for p in four) + r" \\", key + "policies/*/wrong_per_query")
    check(r"\quad cluster 95\% & " + " & ".join("{:.2f}--{:.2f}".format(*P[p]["wrong_per_query_95"]) for p in four) + r" \\",
          key + "policies/*/wrong_per_query_95")
    check("Usable, percent & " + " & ".join(two(P[p]["usable_per_query"]) for p in four) + r" \\", key + "policies/*/usable_per_query")
    d = [main_["C_minus_" + p] for p in ("B2", "B3", "B5")]
    check(f"{two(d[0]['wrong_per_query'])} & \\textbf{{{two(d[1]['wrong_per_query'])}}} & {two(d[2]['wrong_per_query'])} &", key + "C_minus_*/wrong_per_query")
    check(" & ".join(ends(x["wrong_per_query_95"]) for x in d) + " &", key + "C_minus_*/wrong_per_query_95")
    check(" & ".join(two(x["usable_per_query"]) for x in d) + " &", key + "C_minus_*/usable_per_query")
    check(" & ".join(ends(x["usable_per_query_95"]) for x in d) + " &", key + "C_minus_*/usable_per_query_95")
    check(" & ".join(two(x["wrong_both_answered"]) for x in d) + " &", key + "C_minus_*/wrong_both_answered")
    check(" & ".join(ends(x["wrong_both_answered_95"]) for x in d) + " &", key + "C_minus_*/wrong_both_answered_95")
    kinds = s["error_classes_annotator_A"]
    check("were {altered} altered assays or preparations, {variant} variants and {tagged} tagged".format(**kinds["C"]), "error_classes_annotator_A/C")
    check("B3's 30 were {altered}, {variant} and {tagged}".format(**kinds["B3"]), "error_classes_annotator_A/B3")
    check(f"On the {s['unanswerable']['C']['queries']} unanswerable queries no policy", "unanswerable")
    # B3's difference left the abstract when it was shortened; B5's stayed.
    for x, where in ((d[2], "B5"),):
        check(f"{math(x['wrong_per_query'])}", key + f"C_minus_{where}/wrong_per_query (abstract)")
        check(words(x["wrong_per_query_95"]), key + f"C_minus_{where}/wrong_per_query_95 (abstract)")
    check(f"the counts were {b['policies']['C']['wrong']} and {b['policies']['B3']['wrong']} "
          f"({math(b['C_minus_B3']['wrong_per_query'])}, {words(b['C_minus_B3']['wrong_per_query_95'])})", "analyses/annotator B")
    u = s["undisclosed_errors"]["annotator A"]
    check(f"it had {u['C']['undisclosed']} and B3 {u['B3']['undisclosed']} ({math(u['C_minus_B3']['points'])} points, "
          f"{words(u['C_minus_B3']['cluster_bootstrap_95'])})", "undisclosed_errors/annotator A")
    check(f"and B5 {u['B5']['undisclosed']} ({math(u['C_minus_B5']['points'])}, {words(u['C_minus_B5']['cluster_bootstrap_95'])})",
          "undisclosed_errors/annotator A")
    fixed = post["annotator_B_nine_slips_corrected"]["as given otherwise"]["C_minus_B3"]
    check(f"the counts are {fixed['C_wrong']} and {fixed['other_wrong']}", "annotator_B_nine_slips_corrected", "posthoc.json")
    count = post["enzymes_with_an_error"]
    check(f"in the second from {count['B2']}, {count['B3']} and {count['C']}, and {count['B5']} under B5", "enzymes_with_an_error", "posthoc.json")
    many = s["analyses"]["A, queries with several matching rows"]
    check(f"on {many['policies']['B2']['wrong_per_query']:.1f}\\% of the {many['queries']} with several", "analyses/A, queries with several matching rows")
    e = post["C_errors"]
    check(f"of Caterva's {e['all']} errors B5 refused on {e['B5_refused']}, was wrong too on {e['B5_wrong_too']}, and gave a row "
          f"that was not wrong on {e['B5_gave_a_row_that_is_not_wrong']}", "C_errors", "posthoc.json")
    check(f"in {e['with_a_disclosing_note']} of the {e['all']}", "C_errors/with_a_disclosing_note", "posthoc.json")
    w = post["without_that_enzyme"]
    check(f"{w['C_minus_B3']['C_wrong']} of {w['C_minus_B3']['queries']} each; difference {w['C_minus_B3']['points']:.2f}, "
          f"{words(w['C_minus_B3']['cluster_bootstrap_95'])}", "without_that_enzyme/C_minus_B3", "posthoc.json")
    check(f"({w['C_minus_B5']['points']:.2f}, {words(w['C_minus_B5']['cluster_bootstrap_95'])})", "without_that_enzyme/C_minus_B5", "posthoc.json")


def main() -> None:
    A = "annotators/A/"
    ans, many = A + "answerable/", A + "several_rows/"

    def block(where, label, base):
        row(where, label, FOLLOW, base, count, POLICIES)
        row(where, r"\quad percent", FOLLOW, base + "/percent", one, POLICIES)
        if where == "Table 3" and base.endswith("/error"):
            row(where, r"\quad Wilson 95\%", FOLLOW, base + "/wilson_95", span, POLICIES)
        row(where, r"\quad cluster 95\%", FOLLOW, base + "/cluster_bootstrap_95", span, POLICIES)

    pol = ans + "policies/*/"
    block("Table 3", r"\textbf{Attribution error}, of answers", pol + "error")
    row("Table 3", "Enzymes with an error, of 39", FOLLOW, pol + "error/enzymes_with_one", str, POLICIES)
    block("Table 3", "Coverage, of queries with a usable row", pol + "coverage")
    row("Table 3", "Refused, of 382", FOLLOW, pol + "refused", str, POLICIES)
    row("Table 3", "False refusals", FOLLOW, pol + "false_refusals", str, POLICIES)
    for key, label in (("wrong_organism", "Wrong organism"), ("wrong_compound", "Wrong compound"),
                       ("variant", "Protein variant, not merely tagged"), ("tagged", "Tagged or fused protein"),
                       ("altered", "Altered preparation or assay"), ("isozyme", "Isozyme-specific (not an error)")):
        row("Table 3; Figure 3", label, FOLLOW, pol + "classes/" + key, str, POLICIES)
    for key, label in (("error_without_tagged", "Tagged rows not errors"), ("error_with_isozyme", "Isozyme-specific rows errors"),
                       ("error_with_unsure", "Unsure labels errors"), ("protocol_formula_any_non_usable", "Any label but usable an error"),
                       ("coverage_isozyme_usable", "Coverage, isozyme rows usable")):
        block("Table S2", label, pol + key)
    row("Table S2", "False refusals, isozyme rows usable", FOLLOW, pol + "false_refusals_isozyme_usable", str, POLICIES)
    block("Table S2, several rows", "Attribution error", many + "policies/*/error")
    block("Table S2, several rows", "Coverage", many + "policies/*/coverage")

    pairs = ("B3 minus B2", "C minus B2", "C minus B3")
    p = ans + "paired/*/"
    for key, label, form in (
            ("both_answered", "Answered by both", str), ("both_in_error", "Both in error", str), ("neither", "Neither in error", str),
            ("error_difference/points", r"\textbf{Difference in error}, points", one),
            ("error_difference/cluster_bootstrap_95", r"\quad cluster bootstrap 95\%", to),
            ("error_difference/bca_95", r"\quad BCa cluster bootstrap 95\%", to),
            ("error_difference/leave_one_enzyme_out_range", r"\quad range, leaving out one enzyme", to),
            ("coverage_difference/points", "Difference in coverage, points", one),
            ("coverage_difference/cluster_bootstrap_95", r"\quad cluster bootstrap 95\%", to)):
        row("Table 4", label, FOLLOW, p + key, form, pairs)
    for a, b in (("B3", "B2"), ("C", "B2"), ("C", "B3")):
        for who in (a, b):
            add(f"Table 4, {a} minus {b}, only {who} in error", FOLLOW, f"{ans}paired/{a} minus {b}/only_{who}_in_error")

    f, s = lambda w, k, fo=str, t="{}": add(w, FOLLOW, k, fo, t), lambda w, k, fo=str, t="{}": add(w, SUMMARY, k, fo, t)
    c3 = ans + "paired/C minus B3/"
    # The abstract was shortened in the fourth referee pass and no longer
    # carries these two; Table 4 and the Conclusion still do, and are checked.
    f("Table 4", c3 + "both_answered", str, "& {} " + chr(92) * 2)
    f("Conclusion", c3 + "error_difference/points", one, "difference {} points, $-0.6$ to 1.3")
    f("5.2, several rows", many + "paired/C minus B3/error_difference/points", one, "the difference was {} point")
    f("5.2, several rows", many + "paired/C minus B3/error_difference/cluster_bootstrap_95", lambda r: f"$-{abs(r[0]):.1f}$ to {r[1]:.1f}", "({})")
    f("5.4, isozyme as error, C minus B3", c3 + "error_with_isozyme_difference/points", one, "difference {}, $-1.1$ to 1.1")
    f("5.2, median ablation", A + "ablation_median_row_without_commentary", lambda r: f"{r['k']} errors in {r['n']}")
    for who in ("B3", "C"):
        for (start, name) in (("usable", "Usable row"), ("error", "Attribution error"), ("isozyme", "Isozyme-specific row"), ("unsure", "Unsure label")):
            table = get(FOLLOW, A + "fate_of_B2_answers/" + who)
            values = [table.get(f"{start} -> {end}", 0) for end in ("usable", "error", "refused", "isozyme", "unsure")]
            printed = f"{name} & {sum(values)} & " + " & ".join(map(str, values)) + r" \\"
            if printed not in TEX:
                MISSING.append("Table S3: " + printed)
            LINES.append(f"| Table S3, {who}, {name} | {sum(values)}: {'; '.join(map(str, values))} | `paper/results/{FOLLOW}` | {A}fate_of_B2_answers/{who}/{start} -> * |")
        single = get(FOLLOW, f"{A}fate_of_B2_answers_single_row/{who}")
        assert (single["error -> refused"], single["usable -> refused"], single["error -> error"]) == (4, 2, 1)
        LINES.append(f"| 5.2, single-row queries, {who} | 4 of B2's 5 errors refused, 2 usable rows refused | `paper/results/{FOLLOW}` | {A}fate_of_B2_answers_single_row/{who} |")
    f("5.3, errors with a usable row on the page, C", A + "errors_with_a_usable_row_on_the_page/C/with", lambda x: str(len(x)), "For the other {} a usable row was there")
    f("5.3, errors without one, C", A + "errors_with_a_usable_row_on_the_page/C/without", lambda x: str(len(x)), "For {} of Caterva's 17 errors")
    assert [len(get(FOLLOW, A + "errors_with_a_usable_row_on_the_page/B3/" + k)) for k in ("without", "with")] == [11, 5]
    LINES.append(f"| 5.3, the same split for B3 | 11 and 5 | `paper/results/{FOLLOW}` | {A}errors_with_a_usable_row_on_the_page/B3 |")
    f("5.3, tagged answers of C", A + "C_tagged_answers/all", str, "Of its {} tagged answers")
    f("5.3, without a note", A + "C_tagged_answers/without_a_note", str, "answers, {} carried no note")
    LINES.append(f"| 5.4, causes of the 14 refusals | 6; 4; 2; 1; 1 | `paper/results/{FOLLOW}`, `heldout_rows.csv` | {A}refusals/C (query and source), read with the rows of each query |")
    k = A + "kcat_rows_below_the_floor_not_marked_mutant/"
    f("5.4, rows below the kcat bound", k + "rows", str, "The pages hold {} ")
    f("5.4, their EC numbers", k + "ec_numbers", lambda x: str(len(x)), "from {} EC numbers")
    k = A + "fold_between_B2_error_and_usable_row_of_C/"
    f("5.5, fold, pairs", k + "pairs", str, "For the {} queries where Caterva replaced")
    f("5.5, fold, up to 2", k + "up_to_2_fold", str, "at most 2-fold in {}")
    f("5.5, fold, above 300", k + "above_300_fold", str, "more than 300-fold in {}")
    k = A + "spread_among_usable_rows_of_one_query/"
    f("5.5, spread, queries", k + "queries_with_two_or_more", str, "{} queries have two or more usable rows")
    f("5.5, spread, median", k + "median_fold", lambda x: f"{x:.1f}", "a median of {}-fold")
    f("5.5, spread, above 100", k + "above_100_fold", str, "exceeds 100-fold in {}")
    k = A + "what_the_labels_rest_on/"
    f("4, rows labelled variant", k + "rows_labelled_variant", str, "Of the {} distinct rows")
    f("4, matching B3's words", k + "of_them_matching_B3_words", str, "{} contain one of the words")
    f("4, usable, no commentary", k + "of_them_empty_commentary", str, "{} have no commentary at all")
    f("4, usable, wild or native", k + "of_them_saying_wild_type_or_native", str, "only {} say")
    f("7, several accessions", k + "of_them_several_uniprot_accessions_for_that_EC_and_organism", str, "For {} of Caterva's 344")
    k = A + "page_rule_queries/"
    for who in ("B2", "B3", "C"):
        f(f"5.5, page rule, {who}", k + f"error/{who}", lambda r: f"{r['k']} of {r['n']}")
        f(f"5.5, page rule, {who}, percent and interval", k + f"error/{who}", lambda r: rf"{r['percent']:.1f}\%, {span(r['cluster_bootstrap_95'])}")
    f("5.5, page rule, C minus B3", k + "C minus B3/points", one, "Caterva minus B3 was {} points ($-0.8$ to 1.5)")
    for run in "AB":
        got = [get(FOLLOW, f"annotators/{run}/supplement/error/{w}")["k"] for w in ("B2", "B3", "C")]
        assert got == {"A": [3, 2, 2], "B": [2, 1, 0]}[run]
        LINES.append(f"| 5.5, the 23 queries alone, run {run}, B2; B3; C | {got[0]}; {got[1]}; {got[2]} | `paper/results/{FOLLOW}` | annotators/{run}/supplement/error |")
        for w in POLICIES:
            assert get(FOLLOW, f"annotators/{run}/answerable/policies/{w}/error")["k"] == get(FOLLOW, f"{ans}policies/{w}/error")["k"]
    LINES.append(f"| 5.1, run B gives the same error counts | checked for {', '.join(POLICIES)} | `paper/results/{FOLLOW}` | annotators/B/answerable/policies/*/error |")
    for q, qn in (("km", "Km"), ("kcat", "kcat"), ("ki", "Ki")):
        for who in ("B2", "B3", "C"):
            f(f"S2, by quantity, {qn}, {who}", f"{A}errors_by_quantity/{q}/{who}", pair)
    f("S2, four enzymes with most errors, C", A + "errors_in_the_4_enzymes_with_most/C", str, "Four enzymes supply {} of Caterva's 17")
    f("Figure S1, enzymes not shown", A + "enzymes_without_error/and_without_refusal", str, "The {} enzymes with no error")
    f("4, ascending order on the page", "page_order/first_row_has_the_lowest_value", str, "On all {} queries with several rows")
    for key, words in (("answers", "Of Caterva's {} answers"), ("only_row_remaining", "{} were the only row left"),
                       ("lower_of_two_middle", "In {} the lower of two middle rows"), ("median_of_odd_number", "in {} the median of an odd number"),
                       ("nearest_pH_7.4_of_two_middle", "in {} the row nearer pH"), ("control_over_treated_arm", "untreated arm acted in {} answers"),
                       ("native_source_over_recombinant", "native source in {}")):
        f("S1, reason given", "C_reason_given/" + key, str, words)
    f("4, resamples", "draws", lambda n: f"{n // 1000}\\,{n % 1000:03d}", "{} resamples")

    s("4, queries in all", "input_checks/queries", str, "({} queries)")
    s("4, labelling tasks", "input_checks/tasks_in_index", str, "labelling task: {} in all")
    s("5.5, unanswerable, B2", "unanswerable/by_policy/B2/returned_a_value", lambda r: count(r) if isinstance(r, dict) else str(r), "{}")
    s("5.5, repeatability", "agreement/A vs B/all_three_fields_equal", lambda r: f"{r['k']} of {r['n']}" if isinstance(r, dict) else str(r), "{}")
    for who in ("B1", "B2", "C"):
        s(f"S2, tool labels, {who}", f"results/tool/answerable queries/{who}/of_answered/protocol_error", count)
    pages = "heldout_page_enumeration.json"
    for key in ("page_rows_with_value", "not_yielded_with_value", "rows_with_organism_or_compound_misread", "page_rule_answerable",
                "page_rule_answerable_never_asked", "asked_answerable_not_page_rule", "asked_unanswerable"):
        add("5.5; Table S4, row 3", pages, "counts/" + key)
    add("Table S4, row 5", "heldout_run_meta.json", "network/not_sent_host_refuses_this_address")
    add("Table S4, row 5", "heldout_run_meta.json", "queries_with_a_failed_request_by_host/pubchem.ncbi.nlm.nih.gov")
    for who in "bc":
        add(f"S3, development set, {who.upper()}", "devset_summary.json", {"b": "overall/b2", "c": "overall/c"}[who] + "/of_answered/primary_error",
            lambda r: f"{r['k']} of {r['n']}")
    add("S3, refusals", "devset_summary.json", "overall/c/refused", lambda r: str(r["k"]), "8 of its {} refusals")
    add("S3, false refusals", "devset_summary.json", "overall/c/with_usable_row/refused_lost_coverage", lambda r: str(r["k"]), "{} of its 21 refusals")

    held = {(q["query_id"], q["policy"]): q for q in csv.DictReader((RESULTS / "heldout_queries.csv").open(encoding="utf-8"))}
    sources = {}
    for (q, who), line in held.items():
        if who == "C" and line["status"] == "refused":
            sources[line["c_source"]] = sources.get(line["c_source"], 0) + 1
    for label, n in sorted(sources.items(), key=lambda t: -t[1]):
        if not re.search(re.escape("\\src{" + label + "} & " + str(n) + " &"), TEX):
            MISSING.append(f"Table 2: {label} {n}")
        LINES.append(f"| Table 2, {label} | {n} | `paper/results/heldout_queries.csv` | lines with policy C, status refused, by c_source |")

    second()
    third()

    # S3, guard removal: counted from the experiment's own rows, so that
    # re-running it cannot leave the paragraph behind (it did once).
    verdicts = collections.Counter(r.get("verdict") for r in DATA["ablation.json"]["rows"].values())
    applied = sum(n for v, n in verdicts.items() if v != "patch_did_not_apply")
    add("S3, guard removal, edits recorded", "ablation.json", "rows",
        lambda rows: str(len(rows)), "The project records {} edits")
    add("S3, guard removal, verdicts", "ablation.json", "rows",
        lambda _: f"{applied}: {verdicts['caught']} were caught, {verdicts['not_caught']} were not "
                  f"and {verdicts['error']} gave no verdict",
        "The edit still applied for {}.")
    # Stale AT THIS COMMIT, which is not the same as the harness's own count: the
    # rows were produced in six runs on two days, so "patch_did_not_apply" is
    # applicability when each ran. Recomputed here against the working tree.
    stale_now = 0
    for edit in DATA["ablation.json"]["rows"].values():
        spec = json.loads((HERE.parent.parent / "docs" / "mutations"
                           / Path(edit["set_file"]).name).read_text(encoding="utf-8"))
        m = next(x for x in spec["mutations"] if x["id"] == edit["mutation_id"])
        f = HERE.parent.parent / m["file"]
        stale_now += not (f.exists() and m["find"] in f.read_text(encoding="utf-8", errors="ignore"))
    add("S3, guard removal, no longer applied at this commit", "ablation.json", "rows",
        lambda _: str(stale_now), "is among the {} that no longer apply")

    if MISSING:
        raise SystemExit("not found in main.tex:\n" + "\n".join(MISSING))
    by_hand = [
        ("Table 1", "0.00035; 0.47; 3.9; 3.9; 18 rows; reference 737675", "paper/results/heldout_rows.csv", "rows of 2.7.1.130, kcat, Aquifex aeolicus, ATP; answers in heldout_queries.csv and heldout_keyword_baselines.json"),
        ("4, B4 returned the same row as B3", "-", "paper/results/heldout_keyword_baselines.json", "B4 and B3 blocks"),
        ("4, population; ranked", "8472; 7453", "paper/heldout/PROTOCOL.md; paper/heldout/ranking.tsv", "Population; lines under the header"),
        ("4, eligibility and limits", "10; 40; 200; 5", "paper/heldout/PROTOCOL.md", "Sampling rule; Queries"),
        ("4, enzymes", "39", "paper/heldout/fetch_log.tsv", "lines with eligible = yes"),
        ("4, protocol commit to first page", "13 s", "git log of 9123eea; paper/heldout/fetch_log.tsv", "2026-12-24T19:26:44Z; 19:26:57Z"),
        ("4, code commit to results commit", "more than 29 h", "git log of d324f2e and 3d131bd", "2026-12-24T21:28:59Z; 2026-12-26T03:00:20Z"),
        ("4, earlier run", "one row identifier", "paper/heldout/AUDIT.md", "check 4"),
        ("4, single-row queries", "270", "paper/results/heldout_queries.csv", "382 less the 112 with several rows"),
        ("5.4, values", "0.00016; 0.0005; G57A", "paper/results/heldout_rows.csv", "rows of 2.7.1.82, 3.1.26.3 (kcat r1 to r3) and 6.1.1.16 (kcat)"),
        ("5.5, pH pairs", "0.011 and 0.96; 0.05 and 1.83", "paper/results/heldout_followup.json", "C_reason_given/pH_choices"),
        ("6, aldose-6-phosphate reductase", "202-fold", "paper/results/heldout_queries.csv", "1.1.1.200:kcat:a1, c_chosen_because (0.0011 and 0.222)"),
        ("7, Km of ADP", "0.036; 0.26; 0.49", "paper/results/heldout_rows.csv", "6.3.1.21:km:r5 to r7"),
        ("7, answers arguably another quantity", "3", "paper/results/heldout_summary.md", "1.21.99.4:km:a2, 7.2.2.13:km:a1, 7.2.2.13:ki:a2"),
        ("5.6, protocol commit to first page", "34 s", "git log of 70b0011; paper/heldout2/fetch_log.tsv", "2026-12-26T06:51:56Z; 06:52:30Z"),
        ("5.6, pages read; enzymes; ranks", "315; 80; from 201", "paper/heldout2/fetch_log.tsv", "lines; eligible = yes"),
        ("5.6, errors on one enzyme", "10", "paper/heldout2/posthoc.json", "C_errors/its_errors"),
        ("5.7, protocol commit to first page", "1 min 44 s", "git log of e790edd; paper/heldout3/fetch_log.tsv", "2026-12-27T00:45:40Z; 00:47:24Z"),
        ("5.7, pages read; enzymes; ranks", "315; 80; from 516", "paper/heldout3/fetch_log.tsv", "lines; eligible = yes"),
        ("5.7, arms and the primary outcome", "six; C minus C+", "paper/heldout3/PROTOCOL.md", "Arms; Primary outcome"),
        ("5.7, the reading rule the protocol fixed", "excludes 0, or no difference shown", "paper/heldout3/PROTOCOL.md", "Outcomes, first paragraph"),
        ("5.7, the detector on C's 15 error rows", "no reason for any", "Tests/row_form.py altered_enzyme", "each commentary passed through it; the chimera is named FXIa/PKA4"),
        ("2, Davidi et al.", "r2 0.62; 3.5-fold", "paper/related_work_notes.md", "abstract, PMID 26951675"),
        ("3 and Table S1, bounds", "kcat 1e-3 to 1e8 1/s; Km 1e-7 to 1e4 mM", "Tests/fallback_logic.py", "PLAUSIBLE_FOR_SELECTION"),
        ("S3, guard removal, upkeep share", "75 of 209", "paper/results/ablation_summary.md", "By error class, repo_integrity"),
        ("S3, development set", "12 pages; 5 enzymes; 413 queries", "paper/results/devset_summary.md", "page table; overall"),
        ("Table S4, row 1; row 2", "82; 196 of 200", "paper/heldout/DEVIATIONS.md", "entries 1 and 2"),
        ("Table S4, row 5, answered", "44 of 45", "paper/heldout/DEVIATIONS.md", "entry 5"),
        ("Version", "0.7.1", "CITATION.cff", "version"),
    ]
    head = ["# Source of the numbers in main.tex", "",
            "Written by `paper/manuscript/make_numbers.py`; do not edit by hand. Paths are relative to the repository root.",
            "`annotators/A` is label run A (provisional, not adjudicated). Percentages are rounded to one decimal.", "",
            f"**Every cluster-bootstrap, BCa and leave-one-enzyme-out figure comes from `paper/results/{FOLLOW}`** "
            "(`paper/heldout/followup_analyses.py`, 10,000 draws). `heldout_summary.json` has intervals for the same quantities from another set of "
            "draws, which differ by a few tenths of a point; the manuscript does not quote them.", "",
            "## Checked by the script", "", "Each value was read from the file and found in main.tex.", "",
            "| Where | Number | File | Key |", "|---|---|---|---|"]
    tail = ["", "## Read by eye", "", "| Where | Number | File | Where in the file |", "|---|---|---|---|"]
    tail += [f"| {a} | {b} | `{c}` | {d} |" for a, b, c, d in by_hand]
    (HERE / "NUMBERS.md").write_text("\n".join(head + LINES + tail) + "\n", encoding="utf-8")
    print(len(LINES), "entries checked against main.tex;", len(by_hand), "read by eye")


if __name__ == "__main__":
    main()
