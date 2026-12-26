#!/usr/bin/env python3
"""The numbers of the manuscript's main tables, in one file (post hoc, 2026-12-26).

    python paper/heldout/followup_analyses.py

Written after three referee reports and after every result was known, so all of
it is exploratory. It adds no query, row or label. Policies B1, B2 and C are the
main run's; B3 and B5 are the keyword filters of keyword_baselines.py (B4 picks
the same rows as B3 and is checked, not printed).

EVERY enzyme-cluster interval quoted for the main set in the manuscript comes
from paper/results/heldout_followup.json. score_heldout.py draws its own
resamples, so its intervals can differ in the last digit. The resamples here are
the ones of keyword_baselines.py (same seed, same draws), and this script stops
if a count or an interval it shares with heldout_keyword_baselines.json differs,
or if a count it shares with heldout_summary.json does.

Reads only files under paper/. Writes paper/results/heldout_followup.json, .md.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from statistics import NormalDist

import numpy as np

import keyword_baselines as kb
from score_heldout import norm, wilson

RESULTS, HERE = kb.RESULTS, kb.HERE
POLICIES = ["B1", "B2", "B3", "B5", "C"]
SCOPES = ("answerable", "several_rows", "single_row")
NUMBER = re.compile(r"\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")
KCAT_FLOOR = 1e-3          # Tests/fallback_logic.py, PLAUSIBLE_FOR_SELECTION
WILD = re.compile(r"\b(?:wild|native)\b|wild-?type", re.I)


def pct(x: float) -> float:
    return round(100 * float(x), 4)


def is_unsure(label: dict) -> bool:
    return "unsure" in (label["organism_match"], label["compound_match"], label["row_status"])


def matches(label: dict) -> bool:
    return label["organism_match"] == "yes" and label["compound_match"] == "same"


def fold_text(reason: str, carried: str) -> float:
    """Fold between the carried row and the other pH's row its reason names."""
    other = float(re.search(r"against pH [\d.]+, ([\d.e-]+) ", reason).group(1))
    return max(other / float(carried), float(carried) / other)


def main() -> None:
    lines = [q for q in kb.table(RESULTS / "heldout_queries.csv") if q["kind"] == "answerable"]
    line = {(q["query_id"], q["policy"]): q for q in lines}
    queries = [q for q in lines if q["policy"] == "B2"]
    ids = [q["query_id"] for q in queries]
    ec = {q["query_id"]: q["ec"] for q in queries}
    quantity = {q["query_id"]: q["quantity"] for q in queries}
    rows = {r["row_id"]: r for r in kb.table(RESULTS / "heldout_rows.csv")}
    by_table = defaultdict(list)
    for r in rows.values():
        if r["in_any_organism_parse"] == "1":
            by_table[r["ec"], r["quantity"]].append(r)

    exact, pick, extra = {}, {}, {}
    for q in queries:
        i, key = q["query_id"], (norm(q["query_organism"]), norm(q["query_compound"]))
        exact[i] = [r for r in by_table[q["ec"], q["quantity"]]
                    if (norm(r["organism"]), norm(r["compound"])) == key]
        for p, drop in kb.RULES.items():
            pick[i, p] = next((r["row_id"] for r in exact[i] if not drop(r["commentary"])), None)
        for p in ("B1", "C"):
            pick[i, p] = line[i, p]["row_id"] if line[i, p]["status"] == "answered" else None
        assert pick[i, "B2"] == line[i, "B2"]["row_id"] and pick[i, "B3"] == pick[i, "B4"]
        # Ablation: the median row (lower of two middle ones) with no reading of
        # the commentary. A range sorts by its first number.
        def number(r):
            found = NUMBER.match(r["value"] or "")
            return float(found.group(0)) if found else float("inf")
        extra[i] = sorted(exact[i], key=number)[(len(exact[i]) - 1) // 2]["row_id"]

    enzymes = sorted(set(ec.values()))
    at = {e: n for n, e in enumerate(enzymes)}
    draws = np.random.default_rng(kb.SEED).integers(0, len(enzymes), (kb.DRAWS, len(enzymes)))

    def per_enzyme(flags: dict) -> np.ndarray:
        """flags: query -> 0/1; returns an array (enzymes, 2) of sums and counts."""
        out = np.zeros((len(enzymes), 2))
        for i, v in flags.items():
            out[at[ec[i]]] += (v, 1)
        return out

    def rate(flags: dict) -> dict:
        table = per_enzyme(flags)
        k, n = int(table[:, 0].sum()), len(flags)
        s = table[draws].sum(1)
        ok = s[:, 1] > 0
        lo, hi = np.percentile(s[ok, 0] / s[ok, 1], [2.5, 97.5])
        w = wilson(k, n)
        return {"k": k, "n": n, "percent": pct(k / n), "wilson_95": [pct(w[0]), pct(w[1])],
                "cluster_bootstrap_95": [pct(lo), pct(hi)], "enzymes_with_one": int((table[:, 0] > 0).sum())}

    def difference(first: dict, second: dict) -> dict:
        """first minus second in points, on the queries in both; percentile and
        BCa cluster intervals, and the range when any one enzyme is left out."""
        both = [i for i in first if i in second]
        table = per_enzyme({i: first[i] - second[i] for i in both})
        d, n = table[:, 0], table[:, 1]
        point = d.sum() / n.sum()
        den = n[draws].sum(1)
        boot = d[draws].sum(1)[den > 0] / den[den > 0]
        left = np.array([(d.sum() - d[j]) / (n.sum() - n[j]) for j in range(len(d)) if n[j]])
        nd = NormalDist()
        below = (np.sum(boot < point) + 0.5 * np.sum(boot == point)) / len(boot)
        gap = left.mean() - left
        spread = (gap ** 2).sum() ** 1.5
        a = (gap ** 3).sum() / (6 * spread) if spread else 0.0
        z0 = nd.inv_cdf(min(max(below, 1e-6), 1 - 1e-6))
        ends = [100 * nd.cdf(z0 + (z0 + z) / (1 - a * (z0 + z))) for z in (nd.inv_cdf(.025), nd.inv_cdf(.975))]
        return {"queries": len(both), "points": pct(point),
                "cluster_bootstrap_95": [pct(x) for x in np.percentile(boot, [2.5, 97.5])],
                "bca_95": [pct(x) for x in np.percentile(boot, ends)],
                "leave_one_enzyme_out_range": [pct(left.min()), pct(left.max())],
                "enzymes_where_first_is_higher": int((d > 0).sum()),
                "enzymes_where_first_is_lower": int((d < 0).sum())}

    first = lambda r: float(NUMBER.match(r["value"]).group(0)) if NUMBER.match(r["value"] or "") else float("inf")
    many = [i for i in ids if len(exact[i]) > 1]
    page_order = {"queries_with_several_rows": len(many),
                  "first_row_has_the_lowest_value": sum(first(exact[i][0]) == min(map(first, exact[i])) for i in many)}
    out: dict = {"post_hoc": True, "seed": kb.SEED, "draws": kb.DRAWS, "enzymes": len(enzymes),
                 "page_order": page_order, "annotators": {}}
    keep: dict = {}
    for who in "AB":
        given = kb.labels(who)
        lab = lambda i, r: given[i, r]
        has = {i: any(kb.is_usable(lab(i, r["row_id"])) for r in exact[i]) for i in ids}
        has_iso = {i: any(matches(lab(i, r["row_id"])) and lab(i, r["row_id"])["row_status"] in ("usable", "isozyme")
                          for r in exact[i]) for i in ids}
        block: dict = {}
        wrong = {p: {i: int(kb.is_error(lab(i, pick[i, p]))) for i in ids if pick[i, p]} for p in kb.RULES | {"B1": 0, "C": 0}}
        usable = {p: {i: int(bool(pick[i, p]) and kb.is_usable(lab(i, pick[i, p]))) for i in ids} for p in wrong}
        iso_ok = {p: {i: int(bool(pick[i, p]) and matches(lab(i, pick[i, p]))
                             and lab(i, pick[i, p])["row_status"] in ("usable", "isozyme")) for i in ids} for p in wrong}
        for scope in SCOPES:
            chosen = [i for i in ids if scope == "answerable" or (len(exact[i]) > 1) == (scope == "several_rows")]
            part = {}
            for p in POLICIES:
                got = {i: lab(i, pick[i, p]) for i in chosen if pick[i, p]}
                part[p] = {
                    "queries": len(chosen), "refused": len(chosen) - len(got),
                    "answered": rate({i: int(i in got) for i in chosen}),
                    "error": rate({i: wrong[p][i] for i in got}),
                    "error_without_tagged": rate({i: int(kb.is_error(l) and not (
                        matches(l) and l["row_status"] == "tagged")) for i, l in got.items()}),
                    "error_with_isozyme": rate({i: int(kb.is_error(l) or l["row_status"] == "isozyme") for i, l in got.items()}),
                    "error_with_unsure": rate({i: int(kb.is_error(l) or is_unsure(l)) for i, l in got.items()}),
                    "protocol_formula_any_non_usable": rate({i: int(not kb.is_usable(l)) for i, l in got.items()}),
                    "coverage": rate({i: usable[p][i] for i in chosen if has[i]}),
                    "false_refusals": sum(has[i] for i in chosen if not pick[i, p]),
                    "coverage_isozyme_usable": rate({i: iso_ok[p][i] for i in chosen if has_iso[i]}),
                    "false_refusals_isozyme_usable": sum(has_iso[i] for i in chosen if not pick[i, p]),
                    "classes": {c: sum(l["row_status"] == c for l in got.values())
                                for c in ("variant", "tagged", "altered", "isozyme", "unsure")}
                    | {"wrong_organism": sum(l["organism_match"] == "no" for l in got.values()),
                       "wrong_compound": sum(l["compound_match"] == "different" for l in got.values())},
                }
            pairs = {}
            for a, b in (("C", "B2"), ("C", "B3"), ("C", "B5"), ("B3", "B2")):
                one = {i: wrong[a][i] for i in chosen if i in wrong[a]}
                two = {i: wrong[b][i] for i in chosen if i in wrong[b]}
                both = [i for i in one if i in two]
                t = Counter((one[i], two[i]) for i in both)
                pairs[f"{a} minus {b}"] = {
                    "both_answered": len(both), "both_in_error": t[1, 1], f"only_{a}_in_error": t[1, 0],
                    f"only_{b}_in_error": t[0, 1], "neither": t[0, 0],
                    "error_difference": difference(one, two),
                    "error_with_isozyme_difference": difference(
                        *({i: int(wrong[p][i] or lab(i, pick[i, p])["row_status"] == "isozyme")
                           for i in chosen if i in wrong[p]} for p in (a, b))),
                    "coverage_difference": difference({i: usable[a][i] for i in chosen if has[i]},
                                                      {i: usable[b][i] for i in chosen if has[i]}),
                    "discordant": {f"only_{a}": [i for i in both if one[i] > two[i]],
                                   f"only_{b}": [i for i in both if one[i] < two[i]]} if b != "B2" else None,
                }
            block[scope] = {"policies": part, "paired": pairs}

        def outcome(i, p):
            if not pick[i, p]:
                return "refused"
            l = lab(i, pick[i, p])
            return ("error" if kb.is_error(l) else "isozyme" if l["row_status"] == "isozyme"
                    else "unsure" if is_unsure(l) else "usable")

        block["fate_of_B2_answers"] = {
            p: {f"{a} -> {b}": n for (a, b), n in sorted(Counter((outcome(i, "B2"), outcome(i, p)) for i in ids).items())}
            for p in ("B3", "C")}
        block["fate_of_B2_answers_single_row"] = {
            p: {f"{a} -> {b}": n for (a, b), n in sorted(Counter(
                (outcome(i, "B2"), outcome(i, p)) for i in ids if len(exact[i]) == 1).items())} for p in ("B3", "C")}
        block["errors_with_a_usable_row_on_the_page"] = {
            p: {"with": [i for i in wrong[p] if wrong[p][i] and has[i]],
                "without": [i for i in wrong[p] if wrong[p][i] and not has[i]]} for p in ("B2", "B3", "B5", "C")}
        block["errors_by_quantity"] = {
            t: {p: [sum(v for i, v in wrong[p].items() if quantity[i] == t), sum(quantity[i] == t for i in wrong[p])]
                for p in POLICIES} for t in ("km", "kcat", "ki")}
        block["refusals"] = {p: [{"query": i, "usable_row": has[i], "usable_or_isozyme_row": has_iso[i],
                                  "source": line[i, "C"]["c_source"] if p == "C" else "keyword"}
                                 for i in ids if not pick[i, p]] for p in ("B3", "B5", "C")}
        names = {q["ec"]: q["enzyme_name"] for q in queries}
        table = {e: {"name": names[e], "queries": sum(ec[i] == e for i in ids),
                     **{f"{p}_errors": sum(v for i, v in wrong[p].items() if ec[i] == e) for p in ("B2", "B3", "C")},
                     **{f"{p}_refused": sum(ec[i] == e and not pick[i, p] for i in ids) for p in ("B3", "C")}} for e in enzymes}
        block["per_enzyme"] = table
        block["enzymes_without_error"] = {
            "under_B2_B3_and_C": sum(not (t["B2_errors"] or t["B3_errors"] or t["C_errors"]) for t in table.values()),
            "and_without_refusal": sum(not any(t[k] for k in t if k not in ("name", "queries")) for t in table.values())}
        block["errors_in_the_4_enzymes_with_most"] = {
            p: sum(sorted((t[f"{p}_errors"] for t in table.values()), reverse=True)[:4]) for p in ("B2", "B3", "C")}
        median = {i: int(kb.is_error(lab(i, extra[i]))) for i in ids}
        block["ablation_median_row_without_commentary"] = rate(median)
        block["C_minus_that_median_row"] = difference(wrong["C"], median)
        tagged = [i for i in ids if pick[i, "C"] and lab(i, pick[i, "C"])["row_status"] == "tagged"]
        silent = [i for i in tagged if "not the native enzyme" not in line[i, "C"]["c_row_notes"]]
        block["C_tagged_answers"] = {"all": len(tagged), "without_a_note": len(silent),
                                     "their_commentary": {i: line[i, "C"]["row_commentary"] for i in silent}}
        block["remaining_errors_of_B3"] = {i: rows[pick[i, "B3"]]["commentary"] for i in ids if wrong["B3"].get(i)}
        block["remaining_errors_of_B5"] = {i: rows[pick[i, "B5"]]["commentary"] for i in ids if wrong["B5"].get(i)}

        # What the labels rest on.
        task_rows = {r: l for (_, r), l in given.items()}
        variant = [r for r, l in task_rows.items() if l["row_status"] == "variant"]
        good = [rows[pick[i, "C"]] for i in ids if usable["C"][i]]
        block["what_the_labels_rest_on"] = {
            "rows_labelled_variant": len(variant),
            "of_them_matching_B3_words": sum(bool(kb.WORDS.search(rows[r]["commentary"])) for r in variant),
            "of_them_containing_mutant": sum("mutant" in rows[r]["commentary"].lower() for r in variant),
            "C_answers_labelled_usable": len(good),
            "of_them_empty_commentary": sum(not r["commentary"].strip() for r in good),
            "of_them_saying_wild_type_or_native": sum(bool(WILD.search(r["commentary"])) for r in good),
        }
        shared = 0
        for i in ids:
            if usable["C"][i]:
                r = rows[pick[i, "C"]]
                codes = {c for s in by_table.values() for x in s if x["ec"] == r["ec"] and norm(x["organism"]) == norm(r["organism"])
                         for c in re.split(r"[\s,;/]+", x["uniprot"].strip()) if c and c not in ("-",)}
                shared += len(codes) > 1
        block["what_the_labels_rest_on"]["of_them_several_uniprot_accessions_for_that_EC_and_organism"] = shared

        def fold(a, b):
            x, y = (float(NUMBER.match(rows[r]["value"]).group(0)) for r in (a, b))
            return max(x / y, y / x)
        for p in ("B3", "C"):
            moved = [i for i in ids if outcome(i, "B2") == "error" and outcome(i, p) == "usable"]
            f = {i: round(fold(pick[i, "B2"], pick[i, p]), 2) for i in moved}
            block[f"fold_between_B2_error_and_usable_row_of_{p}"] = {
                "pairs": len(f), "up_to_2_fold": sum(v <= 2 for v in f.values()),
                "above_2_up_to_10": sum(2 < v <= 10 for v in f.values()),
                "above_10_up_to_300": sum(10 < v <= 300 for v in f.values()),
                "above_300_fold": sum(v > 300 for v in f.values()),
                "median": round(float(np.median(list(f.values()))), 2), "max": max(f.values()), "each": f}
        spans = []
        for i in ids:
            v = [float(r["value"]) for r in exact[i] if kb.is_usable(lab(i, r["row_id"]))
                 and re.fullmatch(NUMBER, r["value"] or "") and float(r["value"]) > 0]
            if len(v) > 1:
                spans.append((max(v) / min(v), i))
        block["spread_among_usable_rows_of_one_query"] = {
            "queries_with_two_or_more": len(spans), "median_fold": round(float(np.median([s for s, _ in spans])), 4),
            "above_10_fold": sum(s > 10 for s, _ in spans), "above_100_fold": sum(s > 100 for s, _ in spans)}

        # Rows below the kcat floor that no B4 word or code marks as mutant.
        low = [r for (e, t), rs in by_table.items() if t == "kcat" for r in rs
               if re.fullmatch(NUMBER, r["value"] or "") and 0 < float(r["value"]) < KCAT_FLOOR
               and not kb.RULES["B4"](r["commentary"])]
        block["kcat_rows_below_the_floor_not_marked_mutant"] = {
            "rows": len(low), "ec_numbers": sorted({r["ec"] for r in low}),
            "each": [[r["row_id"], r["value"], r["organism"], r["compound"], r["commentary"]] for r in low]}

        # The page rule's queries: those shared with the main run, plus the 23 never asked.
        page = [q for q in kb.table(RESULTS / "heldout_page_rule_queries.csv") if q["kind"] == "answerable"]
        asked = {q["asked_as"] for q in page} & set(ids)
        sup = [q for q in kb.table(RESULTS / "heldout_supplement_queries.csv") if q["kind"] == "answerable"]
        index = {(t["query_id"], t["row_id"]): t["id"] for t in kb.table(HERE / "labels" / "supplement_task_index.tsv", "\t")}
        marks = {l["id"]: l for path in sorted((HERE / "labels" / f"supplement_annotator_{who}").glob("*.tsv"))
                 for l in kb.table(path, "\t")}
        sup_rows = defaultdict(list)
        for r in kb.table(RESULTS / "heldout_supplement_rows.csv"):
            if r["has_value"] == "1":
                sup_rows[r["ec"], r["quantity"]].append(r)
        combined = {p: {i: v for i, v in wrong[p].items() if i in asked} for p in ("B1", "B2", "B3", "C")}
        only = {p: {} for p in combined}
        unlabelled = []
        for q in sup:
            i = q["query_id"]
            ec[i] = q["ec"]
            if q["status"] == "answered" and q["policy"] in only:
                only[q["policy"]][i] = int(kb.is_error(marks[index[i, q["row_id"]]]))
            if q["policy"] == "B2":
                key = (norm(q["query_organism"]), norm(q["query_compound"]))
                same = [r for r in sup_rows[q["ec"], q["quantity"]] if (norm(r["organism"]), norm(r["compound"])) == key]
                assert same and same[0]["row_id"] == q["row_id"], i
                r = next((r for r in same if not kb.RULES["B3"](r["commentary"])), None)
                if r is not None and (i, r["row_id"]) in index:
                    only["B3"][i] = int(kb.is_error(marks[index[i, r["row_id"]]]))
                elif r is not None:
                    unlabelled.append(i)
        block["supplement"] = {"queries": len({q["query_id"] for q in sup}), "B3_rows_without_a_label": unlabelled,
                               "error": {p: rate(v) for p, v in only.items()},
                               "C minus B2": difference(only["C"], only["B2"]), "C minus B3": difference(only["C"], only["B3"])}
        for p in combined:
            combined[p].update(only[p])
        block["page_rule_queries"] = {
            "queries": len(page), "shared_with_main": len(asked),
            "error": {p: rate(v) for p, v in combined.items()},
            "C minus B2": difference(combined["C"], combined["B2"]), "C minus B3": difference(combined["C"], combined["B3"])}
        out["annotators"][who] = block

    # Rules that chose among several rows, as the resolver's own reason states them.
    why = {i: line[i, "C"]["c_chosen_because"] for i in ids if pick[i, "C"]}
    says = lambda text: [i for i in why if text in why[i]]
    out["C_reason_given"] = {
        "answers": len(why), "only_row_remaining": len(says("is the only row remaining")),
        "median_of_odd_number": len(says("is the median of the")),
        "lower_of_two_middle": len(says("is the lower of the two middle values")),
        "nearest_pH_7.4_of_two_middle": len(says("the row nearest pH 7.4 was taken")),
        "native_source_over_recombinant": len(says("of a recombinant or transgenic preparation passed over")),
        "control_over_treated_arm": len(says("passed over for the same paper's control without it")),
        "wide_spread_flagged_over_100_fold": len(says("the literature disagrees by more than")),
        "pH_choices": {i: re.search(r"differing only in pH \((.*?)\)", why[i]).group(1) + "; carried " + line[i, "C"]["row_value"]
                       for i in says("the row nearest pH 7.4 was taken")},
        "pH_choice_fold_between_the_two_rows": {i: round(fold_text(why[i], line[i, "C"]["row_value"]), 1)
                                for i in says("the row nearest pH 7.4 was taken")},
        "answered_from_a_row_without_compound_name": [i for i in ids if line[i, "C"]["c_row_match"].startswith("without")],
    }

    # -- agreement with the two other result files --
    ref = json.loads((RESULTS / "heldout_keyword_baselines.json").read_text())["annotators"]
    main_file = json.loads((RESULTS / "heldout_summary.json").read_text())["results"]
    checks = 0
    for who, block in out["annotators"].items():
        for scope in ("answerable", "several_rows"):
            for p in ("B2", "B3", "B5", "C"):
                mine, theirs = block[scope]["policies"][p], ref[who][scope][p]
                assert (mine["error"]["k"], mine["error"]["n"], mine["coverage"]["k"], mine["false_refusals"]) == (
                    theirs["errors"], theirs["answered"], theirs["usable_answers"], theirs["false_refusals"]), (who, scope, p)
                assert all(abs(a - b) <= 0.0501 for a, b in zip(mine["error"]["cluster_bootstrap_95"], theirs["cluster_bootstrap_95"]))
                checks += 2
                if p != "C":
                    a, b = block[scope]["paired"][f"C minus {p}"]["error_difference"], theirs["paired_with_C"]
                    assert all(abs(x - y) <= 0.0501 for x, y in zip(a["cluster_bootstrap_95"], b["cluster_bootstrap_95"]))
                    checks += 1
        for scope, name in (("answerable", "answerable queries"), ("several_rows", "multi-row queries")):
            for p in ("B1", "B2", "C"):
                mine, theirs = block[scope]["policies"][p], main_file[who][name][p]
                for a, b in ((mine["error"], theirs["of_answered"]["protocol_error"]),
                             (mine["error_without_tagged"], theirs["of_answered"]["narrow_error"]),
                             (mine["error_with_isozyme"], theirs["of_answered"]["widest_error"]),
                             (mine["coverage"], theirs["strict"]["coverage"])):
                    assert (a["k"], a["n"]) == (b["k"], b["n"]), (who, scope, p)
                    checks += 1
    out["checks_against_other_result_files_passed"] = checks

    (RESULTS / "heldout_followup.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    show = lambda r: f"{r['k']}/{r['n']} = {r['percent']:.1f}% ({r['cluster_bootstrap_95'][0]:.1f} to {r['cluster_bootstrap_95'][1]:.1f})"
    md = ["# Follow-up analyses of the held-out set (post hoc)", "",
          "Written by `paper/heldout/followup_analyses.py`. AI labels, unadjudicated. Brackets: enzyme-cluster",
          "bootstrap, 95%. Everything here was specified after the results were known.", ""]
    titles = ("error", "error_without_tagged", "error_with_isozyme", "error_with_unsure", "protocol_formula_any_non_usable",
              "coverage", "coverage_isozyme_usable", "answered")
    for who, block in out["annotators"].items():
        for scope in SCOPES:
            md += [f"## Annotator {who}, {scope.replace('_', ' ')}", "", "| | " + " | ".join(POLICIES) + " |", "|---" * 6 + "|"]
            for t in titles:
                md.append(f"| {t.replace('_', ' ')} | " + " | ".join(show(block[scope]["policies"][p][t]) for p in POLICIES) + " |")
            for t in ("refused", "false_refusals", "false_refusals_isozyme_usable"):
                md.append(f"| {t.replace('_', ' ')} | " + " | ".join(str(block[scope]["policies"][p][t]) for p in POLICIES) + " |")
            md += ["", "| pair | both answered | error difference, points | percentile | BCa | leave one enzyme out |", "|---" * 6 + "|"]
            for name, p in block[scope]["paired"].items():
                d = p["error_difference"]
                md.append(f"| {name} | {p['both_answered']} | {d['points']:.1f} | " + " | ".join(
                    f"{d[k][0]:.1f} to {d[k][1]:.1f}" for k in ("cluster_bootstrap_95", "bca_95", "leave_one_enzyme_out_range")) + " |")
            md.append("")
    md += ["All other blocks (fates, refusals, label content, fold differences, kcat floor, page-rule set,",
           "reasons) are in the JSON file.", ""]
    (RESULTS / "heldout_followup.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md[:40]))
    print("checks passed:", checks)


if __name__ == "__main__":
    main()
