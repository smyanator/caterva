#!/usr/bin/env python3
"""Score the held-out benchmark (PROTOCOL.md, "Labels and scores").

Reads only files on disk; calls no Caterva code and no network.

    paper/results/heldout_queries.csv     one line per (query, policy)
    paper/results/heldout_rows.csv        every parsed row, with the tool labels
    paper/heldout/labels/tasks/           the label tasks (one per (query, row))
    paper/heldout/labels/task_index.tsv   task id -> (query_id, row_id)
    paper/heldout/labels/annotator_A/     independent provisional labels, A
    paper/heldout/labels/annotator_B/     independent provisional labels, B
    paper/results/heldout_supplement_queries.csv, heldout_supplement_rows.csv,
    paper/heldout/labels/supplement_*     the same for the supplementary set
                                          (DEVIATIONS.md, entry 3)
    paper/results/heldout_run_meta.json, heldout_page_enumeration.json
                                          counts quoted in the limitations

Writes

    paper/results/heldout_summary.json
    paper/results/heldout_summary.md
    paper/results/heldout_for_adjudication.md

LABEL SOURCES (kept separate, never merged)
-------------------------------------------
tool        Caterva's own row classifiers, as recorded by run_heldout.py.
            Circular for policy C by construction.
A, B        the two annotation files, each used alone.
consensus   a field has a value only where A and B gave the same definite
            value; a field on which they differ, or which either marked
            "unsure", is UNRESOLVED. Nothing is adjudicated here.

A and B are two runs of the same kind of AI annotator given the same guide.
Their agreement is repeatability, not independent agreement.

A label that is absent, duplicated or outside the vocabulary is not repaired:
the item is UNLABELLED for that source and is counted in its own line.

VOCABULARY of an annotation line
    organism_match  yes | no | unsure
    compound_match  same | different | unsure
    row_status      usable | variant | tagged | isozyme | altered | unsure

ERROR CLASSES of a returned row
    wrong organism    organism_match = no         (tool: tool_wrong_organism)
    wrong compound    compound_match = different  (tool: tool_wrong_compound)
    variant           row_status = variant        (tool: tool_variant_mutant)
    tagged            row_status = tagged         (tool: tool_construct, the
                      nearest tool class; it also covers isolated domains,
                      fusions and added cosolvent, so it is not the same set)
    isozyme-specific  row_status = isozyme        (tool: tool_variant_isozyme)
    altered           row_status = altered        (tool: tool_altered_prep)
    tool only: predicted (tool_predicted), parser-flagged (tool_flagged).
An annotation gives one row_status per row; the tool's flags are not
exclusive, so one row can count in several tool classes.

    PROTOCOL ERROR     the headline: PROTOCOL.md's class set, i.e. wrong
                       organism, wrong compound, protein variant INCLUDING
                       tagged, altered preparation or assay.
    narrow error       secondary: protocol error without the tagged rows.
    widest error       secondary: protocol error + isozyme-specific rows.
                       (An earlier version of this file printed the narrow line
                       as the "primary error"; DEVIATIONS.md, entry 4.)
    any tool flag      tool source only: widest + predicted + flagged.

    usable (strict)    labelled, every field definite, no class at all.
    usable (lenient)   as strict, but a tagged or isozyme-specific row counts
                       as usable.
    unresolved         labelled, at least one field without a definite value.
                       An unresolved row is neither usable nor (unless another
                       field is a definite error) an error; it stays in every
                       denominator and has its own line.

A QUERY'S EXACTLY-MATCHING ROWS are the parsed rows (any-organism parse, with
a compound name) whose organism and compound cells equal the query's,
case-insensitively and whitespace-normalised: the rule run_heldout.py used for
B2 and for n_rows_exact_organism_compound (recomputed here and compared).
Every such row has a label task. For the tool source an exactly-matching row
has no wrong-organism / wrong-compound flag by construction.

    usable row exists = yes           some exactly-matching row is usable
                      = undetermined  none is usable, but one is unresolved or
                                      unlabelled
                      = no            every exactly-matching row is a definite
                                      non-usable row, or there is none
    coverage          queries answered with a usable row, among the "yes"
                      queries / the "yes" queries. A usable answer on a query
                      outside that set is counted in its own line.
    C abstention      justified ("no"), lost coverage ("yes"), undetermined.
    multi-row query   more than one exactly-matching row.

PAIRED COMPARISON, C against B2 (post hoc: not in PROTOCOL.md)
    answerable queries that both policies answered; 2x2 table of protocol
    error / no protocol error; exact two-sided McNemar test (binomial on the
    discordant pairs, which treats queries as independent); cluster bootstrap
    interval of the difference in protocol-error rate, C minus B2. A row whose
    label is unresolved without a definite error counts as "no protocol error".

SUPPLEMENTARY SET
    The page-rule queries never asked in the main run. Scored by the same
    functions from its own files, reported in its own block, never merged into
    a main rate. One line, "main + supplement (post hoc)", pools the two as a
    sensitivity check. Its exactly-matching rows are the rows of the page
    reader that carry a value, the rule run_supplement.py used.

INTERVALS
    Wilson 95% score interval for every k/n.
    Cluster bootstrap: the 39 enzymes are resampled with replacement, 10,000
    times, seed 20261224; the rate is recomputed as (sum of numerators) /
    (sum of denominators) over the resampled enzymes; the interval is the
    2.5th to 97.5th percentile. Resamples with a zero denominator are left
    out and counted. The same resamples are used for every rate, for the C - B2
    differences and for the supplement.

Nothing in this file decides whether a label is right.
"""
from __future__ import annotations

import collections
import csv
import glob
import json
import math
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PAPER = os.path.dirname(HERE)
RESULTS = os.path.join(PAPER, "results")
LABELS = os.path.join(HERE, "labels")

SEED = 20261224
RESAMPLES = 10_000

POLICIES = ("B1", "B2", "C")
SOURCES = ("A", "B", "consensus", "tool")      # tool last: circular for policy C
SOURCE_TITLE = {
    "tool": "Tool labels (Caterva's own classifiers; circular for C)",
    "A": "Annotator A (provisional, unadjudicated)",
    "B": "Annotator B (provisional, unadjudicated)",
    "consensus": "A and B agree (disagreements and \"unsure\" counted as unresolved)",
}
VOCAB = {
    "organism_match": ("yes", "no", "unsure"),
    "compound_match": ("same", "different", "unsure"),
    "row_status": ("usable", "variant", "tagged", "isozyme", "altered", "unsure"),
}
FIELDS = tuple(VOCAB)
CLASSES = ("wrong_organism", "wrong_compound", "variant", "tagged", "isozyme", "altered",
           "predicted", "flagged")
CLASS_TITLE = {
    "wrong_organism": "wrong organism", "wrong_compound": "wrong compound",
    "variant": "variant", "tagged": "tagged", "isozyme": "isozyme-specific",
    "altered": "altered preparation or assay", "predicted": "predicted value (tool only)",
    "flagged": "parser-flagged row (tool only)",
}
PROTOCOL = {"wrong_organism", "wrong_compound", "variant", "tagged", "altered"}   # headline
NARROW = PROTOCOL - {"tagged"}
WIDEST = PROTOCOL | {"isozyme"}
BLIND_SUBSET = 60
# AUDIT.md, section 8: answers labelled usable that are arguably not the quantity asked.
NOT_THE_QUANTITY = {
    "1.21.99.4:km:a2": "an \"apparent Km\" in a cell line",
    "7.2.2.13:km:a1": "an \"apparent dissociation constant\"",
    "7.2.2.13:ki:a2": "a \"half maximum inhibition of pump current\" filed as a Ki",
}
TOOL_STATUS = {"usable": "usable", "variant_mutant": "variant", "variant_isozyme": "isozyme",
               "altered_prep": "altered", "construct": "tagged", "predicted": "predicted",
               "flagged": "flagged"}
QUANTITY_TITLE = {"km": "Km", "kcat": "kcat", "ki": "Ki"}


def norm(text) -> str:
    return " ".join(str(text or "").split()).lower()


def wilson(k: int, n: int, z: float = 1.959963984540054):
    if n == 0:
        return None
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def frac(k: int, n: int) -> dict:
    ci = wilson(k, n)
    return {"k": k, "n": n, "rate": None if n == 0 else round(k / n, 4),
            "wilson95": None if ci is None else [round(ci[0], 6), round(ci[1], 6)]}


def show(f: dict) -> str:
    if f["n"] == 0:
        return f"{f['k']}/0"
    lo, hi = f["wilson95"]
    return f"{f['k']}/{f['n']} = {100 * f['k'] / f['n']:.1f}% ({100 * lo:.1f}-{100 * hi:.1f})"


def cell(text) -> str:
    return str(text if text is not None else "").replace("|", "\\|").replace("\n", " ").strip()


# ------------------------------------------------------------------ inputs ---

def read_csv(path: str) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def read_tsv(path: str) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))


def load_annotator(folder: str, task_ids: set[str]) -> tuple[dict, dict]:
    """(labels, validation). labels: task id -> {field: value, "note": str}
    for ids that occur exactly once with every field inside the vocabulary.
    Everything else is listed in validation and left unlabelled."""
    files = sorted(glob.glob(os.path.join(folder, "*.tsv")))
    seen: dict[str, list] = collections.defaultdict(list)
    problems: list[dict] = []
    bad_headers: list[str] = []
    lines_total = 0
    for path in files:
        rel = os.path.relpath(path, PAPER)
        with open(path, encoding="utf-8", newline="") as fh:
            raw = fh.read().split("\n")
        header = raw[0].rstrip("\r").split("\t")
        if header[:4] != ["id", "organism_match", "compound_match", "row_status"]:
            bad_headers.append(rel)
            problems.append({"file": rel, "line": 1, "id": "", "problem": f"header is {header!r}"})
            continue
        for n, line in enumerate(raw[1:], 2):
            line = line.rstrip("\r")
            if not line.strip():
                continue
            lines_total += 1
            parts = line.split("\t")
            if len(parts) < 4:
                problems.append({"file": rel, "line": n, "id": parts[0],
                                 "problem": f"{len(parts)} fields, at least 4 expected"})
                seen[parts[0]].append(None)
                continue
            record = {f: parts[i + 1].strip() for i, f in enumerate(FIELDS)}
            record["note"] = "\t".join(parts[4:]).strip()
            bad = [f"{f}={record[f]!r}" for f in FIELDS if record[f] not in VOCAB[f]]
            if bad:
                problems.append({"file": rel, "line": n, "id": parts[0],
                                 "problem": "outside vocabulary: " + ", ".join(bad)})
                seen[parts[0]].append(None)
            else:
                seen[parts[0]].append(record)
    duplicated = sorted(i for i, v in seen.items() if len(v) > 1)
    unknown = sorted(i for i in seen if i not in task_ids)
    missing = sorted(task_ids - set(seen))
    labels = {i: v[0] for i, v in seen.items()
              if len(v) == 1 and v[0] is not None and i in task_ids}
    validation = {
        "files": len(files), "label_lines": lines_total, "tasks": len(task_ids),
        "valid_labels": len(labels),
        "missing_ids": missing, "duplicated_ids": duplicated, "unknown_ids": unknown,
        "malformed": problems, "files_with_bad_header": bad_headers,
        "unlabelled_tasks": sorted(task_ids - set(labels)),
        "value_counts": {f: dict(sorted(collections.Counter(v[f] for v in labels.values()).items()))
                         for f in FIELDS},
        "notes_non_empty": sum(1 for v in labels.values() if v["note"]),
    }
    return labels, validation


# ---------------------------------------------------------------- judgement ---

def judgement_from_fields(fields: dict | None) -> dict:
    """fields: {field: value or None (unresolved)}; None = unlabelled."""
    if fields is None:
        return {"labelled": False, "classes": set(), "unresolved": set(), "fields": None}
    classes, unresolved = set(), set()
    org, cmp_, status = (fields[f] for f in FIELDS)
    if org == "no":
        classes.add("wrong_organism")
    elif org != "yes":
        unresolved.add("organism_match")
    if cmp_ == "different":
        classes.add("wrong_compound")
    elif cmp_ != "same":
        unresolved.add("compound_match")
    if status in ("variant", "tagged", "isozyme", "altered"):
        classes.add(status)
    elif status != "usable":
        unresolved.add("row_status")
    return {"labelled": True, "classes": classes, "unresolved": unresolved, "fields": dict(fields)}


def consensus_fields(a: dict | None, b: dict | None) -> dict | None:
    if a is None or b is None:
        return None
    return {f: (a[f] if a[f] == b[f] and a[f] != "unsure" else None) for f in FIELDS}


def strict_usable(j: dict) -> bool:
    return j["labelled"] and not j["classes"] and not j["unresolved"]


def lenient_usable(j: dict) -> bool:
    return j["labelled"] and not (j["classes"] - {"tagged", "isozyme"}) and not j["unresolved"]


def definite_non_usable(j: dict, usable) -> bool:
    """Labelled, and not usable for a reason that is a definite class."""
    if not j["labelled"]:
        return False
    excluded = j["classes"] if usable is strict_usable else j["classes"] - {"tagged", "isozyme"}
    return bool(excluded)


def exists(judgements: list[dict], usable) -> str:
    if any(usable(j) for j in judgements):
        return "yes"
    if all(definite_non_usable(j, usable) for j in judgements):
        return "no"            # also the empty list
    return "undetermined"


# ------------------------------------------------------------------ measures ---

def measures(queries: list[dict], source: str, policy: str) -> dict:
    """Every count for one policy, one label source, one set of queries."""
    n = len(queries)
    answered = [q for q in queries if q["policy"][policy]["status"] == "answered"]
    refused = [q for q in queries if q["policy"][policy]["status"] != "answered"]
    js = [(q, q["policy"][policy]["judgement"][source]) for q in answered]
    na = len(answered)
    out = {
        "queries": n,
        "answered": frac(na, n),
        "refused": frac(len(refused), n),
        "of_answered": {},
    }
    oa = out["of_answered"]
    for c in CLASSES:
        if source != "tool" and c in ("predicted", "flagged"):
            continue
        oa[c] = frac(sum(1 for _, j in js if c in j["classes"]), na)
    oa["protocol_error"] = frac(sum(1 for _, j in js if j["classes"] & PROTOCOL), na)
    oa["narrow_error"] = frac(sum(1 for _, j in js if j["classes"] & NARROW), na)
    oa["widest_error"] = frac(sum(1 for _, j in js if j["classes"] & WIDEST), na)
    if source == "tool":
        oa["any_tool_flag"] = frac(sum(1 for _, j in js if j["classes"]), na)
    oa["usable_strict"] = frac(sum(1 for _, j in js if strict_usable(j)), na)
    oa["usable_lenient"] = frac(sum(1 for _, j in js if lenient_usable(j)), na)
    oa["unresolved"] = frac(sum(1 for _, j in js if j["labelled"] and j["unresolved"]), na)
    oa["unresolved_and_no_definite_error"] = frac(
        sum(1 for _, j in js if j["labelled"] and j["unresolved"] and not j["classes"]), na)
    oa["unlabelled"] = frac(sum(1 for _, j in js if not j["labelled"]), na)

    for tag, usable, key in (("strict", strict_usable, "exists_strict"),
                             ("lenient", lenient_usable, "exists_lenient")):
        yes = [q for q in queries if q[key][source] == "yes"]
        no = [q for q in queries if q[key][source] == "no"]
        und = [q for q in queries if q[key][source] == "undetermined"]
        yes_ids = {q["query_id"] for q in yes}
        no_ids = {q["query_id"] for q in no}
        covered = sum(1 for q, j in js if q["query_id"] in yes_ids and usable(j))
        block = {
            "queries_with_usable_row": len(yes),
            "queries_with_no_usable_row": len(no),
            "queries_undetermined": len(und),
            "coverage": frac(covered, len(yes)),
            "usable_answer_outside_denominator": sum(
                1 for q, j in js if q["query_id"] not in yes_ids and usable(j)),
            "usable_row_exists_answered_not_usable": frac(
                sum(1 for q, j in js if q["query_id"] in yes_ids and not usable(j)), len(yes)),
            "lost_coverage": frac(sum(1 for q in refused if q["query_id"] in yes_ids), len(yes)),
            "no_usable_row_refused": frac(
                sum(1 for q in refused if q["query_id"] in no_ids), len(no)),
            "no_usable_row_answered": frac(
                sum(1 for q in answered if q["query_id"] in no_ids), len(no)),
            "refusals": len(refused),
            "refusals_justified": frac(
                sum(1 for q in refused if q["query_id"] in no_ids), len(refused)),
            "refusals_lost_coverage": frac(
                sum(1 for q in refused if q["query_id"] in yes_ids), len(refused)),
            "refusals_undetermined": frac(
                sum(1 for q in refused if q["query_id"] not in yes_ids | no_ids), len(refused)),
        }
        out[tag] = block
    return out


MEASURE_ROWS = [
    ("answered, of queries", lambda m, s: m["answered"]),
    ("refused, of queries", lambda m, s: m["refused"]),
    ("wrong organism, of answered", lambda m, s: m["of_answered"]["wrong_organism"]),
    ("wrong compound, of answered", lambda m, s: m["of_answered"]["wrong_compound"]),
    ("variant, of answered", lambda m, s: m["of_answered"]["variant"]),
    ("altered preparation or assay, of answered", lambda m, s: m["of_answered"]["altered"]),
    ("tagged, of answered", lambda m, s: m["of_answered"]["tagged"]),
    ("isozyme-specific, of answered (not in the protocol's classes)", lambda m, s: m["of_answered"]["isozyme"]),
    ("predicted value, of answered (tool only)", lambda m, s: m["of_answered"].get("predicted")),
    ("parser-flagged row, of answered (tool only)", lambda m, s: m["of_answered"].get("flagged")),
    ("**PROTOCOL ERROR (headline: wrong organism / wrong compound / variant incl. tagged / altered), of answered**",
     lambda m, s: m["of_answered"]["protocol_error"]),
    ("secondary, narrow: protocol error without tagged, of answered",
     lambda m, s: m["of_answered"]["narrow_error"]),
    ("secondary, widest: protocol error + isozyme-specific, of answered",
     lambda m, s: m["of_answered"]["widest_error"]),
    ("any tool flag (adds predicted, parser-flagged), of answered (tool only)",
     lambda m, s: m["of_answered"].get("any_tool_flag")),
    ("usable row (strict), of answered", lambda m, s: m["of_answered"]["usable_strict"]),
    ("unresolved label, of answered", lambda m, s: m["of_answered"]["unresolved"]),
    ("unresolved label and no definite error, of answered",
     lambda m, s: m["of_answered"]["unresolved_and_no_definite_error"]),
    ("unlabelled, of answered", lambda m, s: m["of_answered"]["unlabelled"]),
    ("COVERAGE: answered with a usable row, of queries with a usable exactly-matching row",
     lambda m, s: m["strict"]["coverage"]),
    ("usable row exists: answered with a row that is not usable",
     lambda m, s: m["strict"]["usable_row_exists_answered_not_usable"]),
    ("usable row exists: refused (lost coverage)", lambda m, s: m["strict"]["lost_coverage"]),
    ("no usable row: refused", lambda m, s: m["strict"]["no_usable_row_refused"]),
    ("no usable row: answered anyway", lambda m, s: m["strict"]["no_usable_row_answered"]),
    ("refusals that are justified (no usable row), of refusals",
     lambda m, s: m["strict"]["refusals_justified"]),
    ("refusals that are lost coverage (usable row exists), of refusals",
     lambda m, s: m["strict"]["refusals_lost_coverage"]),
    ("refusals where a usable row is undetermined, of refusals",
     lambda m, s: m["strict"]["refusals_undetermined"]),
    ("usable answers on queries outside the coverage denominator (count)",
     lambda m, s: m["strict"]["usable_answer_outside_denominator"]),
    ("lenient (tagged / isozyme-specific count as usable): coverage",
     lambda m, s: m["lenient"]["coverage"]),
    ("lenient: usable row exists, refused (lost coverage)",
     lambda m, s: m["lenient"]["lost_coverage"]),
    ("lenient: no usable row, refused", lambda m, s: m["lenient"]["no_usable_row_refused"]),
]


def measure_table(block: dict, source: str) -> list[str]:
    lines = ["| measure: k/n = rate (Wilson 95%) | B1 naive first hit | B2 filtered first hit | C Caterva |",
             "|---|---|---|---|"]
    for title, get in MEASURE_ROWS:
        values = [get(block[p], source) for p in POLICIES]
        if all(v is None for v in values):
            continue
        cells = [show(v) if isinstance(v, dict) else str(v) for v in values]
        lines.append(f"| {title} | " + " | ".join(cells) + " |")
    return lines


# ---------------------------------------------------------------- agreement ---

def kappa(pairs: list[tuple[str, str]]) -> dict:
    n = len(pairs)
    if n == 0:
        return {"n": 0, "agree": 0, "raw_agreement": None, "kappa": None}
    agree = sum(1 for a, b in pairs if a == b)
    ca = collections.Counter(a for a, _ in pairs)
    cb = collections.Counter(b for _, b in pairs)
    po = agree / n
    pe = sum(ca[k] * cb.get(k, 0) for k in ca) / (n * n)
    k = None if pe == 1 else (po - pe) / (1 - pe)
    ci = wilson(agree, n)
    table = collections.Counter(pairs)
    return {"n": n, "agree": agree, "raw_agreement": round(po, 4),
            "raw_agreement_wilson95": [round(ci[0], 6), round(ci[1], 6)],
            "expected_agreement": round(pe, 4),
            "kappa": None if k is None else round(k, 4),
            "confusion": {f"{a} / {b}": c for (a, b), c in sorted(table.items())}}


# ---------------------------------------------------------------- bootstrap ---

def bootstrap(per_enzyme: dict[str, tuple[int, int]], enzymes: list[str],
              draws: np.ndarray) -> dict:
    """draws: RESAMPLES x len(enzymes) matrix of multiplicities."""
    num = np.array([per_enzyme.get(e, (0, 0))[0] for e in enzymes], dtype=float)
    den = np.array([per_enzyme.get(e, (0, 0))[1] for e in enzymes], dtype=float)
    k, n = int(num.sum()), int(den.sum())
    out = {"k": k, "n": n, "rate": None if n == 0 else round(k / n, 4),
           "enzymes_with_denominator": int((den > 0).sum()),
           "enzymes_with_numerator": int((num > 0).sum())}
    if n == 0:
        out.update({"bootstrap95": None, "resamples_used": 0})
        return out
    bn, bd = draws @ num, draws @ den
    ok = bd > 0
    rates = bn[ok] / bd[ok]
    lo, hi = np.percentile(rates, [2.5, 97.5])
    out.update({"bootstrap95": [round(float(lo), 4), round(float(hi), 4)],
                "resamples_used": int(ok.sum())})
    return out


def show_boot(b: dict) -> str:
    if b["n"] == 0:
        return f"{b['k']}/0"
    lo, hi = b["bootstrap95"]
    extra = "" if b["resamples_used"] == RESAMPLES else f" [{b['resamples_used']} resamples]"
    return f"{b['k']}/{b['n']} = {100 * b['k'] / b['n']:.1f}% ({100 * lo:.1f}-{100 * hi:.1f}){extra}"


# -------------------------------------------------------- one set of queries ---

def tool_judgement(line: dict | None, row: dict) -> dict:
    src = line if line is not None else row
    classes = set()
    if line is not None:
        if line["tool_wrong_organism"] == "1":
            classes.add("wrong_organism")
        if line["tool_wrong_compound"] == "1":
            classes.add("wrong_compound")
    for col, c in (("tool_variant_mutant", "variant"), ("tool_variant_isozyme", "isozyme"),
                   ("tool_altered_prep", "altered"), ("tool_construct", "tagged"),
                   ("tool_predicted", "predicted"), ("tool_flagged", "flagged")):
        if src[col] == "1":
            classes.add(c)
    fields = {"organism_match": "no" if "wrong_organism" in classes else "yes",
              "compound_match": "different" if "wrong_compound" in classes else "same",
              "row_status": TOOL_STATUS[src["tool_row_class"]]}
    return {"labelled": True, "classes": classes, "unresolved": set(), "fields": fields}


def load_set(prefix: str, label_prefix: str, usable_as_candidate) -> dict:
    """Read one set (main or supplement) and attach every judgement.
    usable_as_candidate(row): the rows B2 may choose from in that set."""
    q_lines = read_csv(os.path.join(RESULTS, f"{prefix}_queries.csv"))
    row_lines = read_csv(os.path.join(RESULTS, f"{prefix}_rows.csv"))
    index = read_tsv(os.path.join(LABELS, f"{label_prefix}task_index.tsv"))
    tasks: dict[str, dict] = {}
    for path in sorted(glob.glob(os.path.join(LABELS, f"{label_prefix}tasks", "*.tsv"))):
        for t in read_tsv(path):
            tasks[t["id"]] = t
    rows = {r["row_id"]: r for r in row_lines}
    task_of = {(t["query_id"], t["row_id"]): t["id"] for t in index}
    pair_of = {t["id"]: (t["query_id"], t["row_id"]) for t in index}
    task_ids = set(pair_of)
    checks = {
        "query_lines": len(q_lines), "rows": len(rows), "tasks_in_index": len(index),
        "tasks_in_batch_files": len(tasks),
        "index_ids_unique": len(task_ids) == len(index),
        "index_ids_equal_batch_ids": task_ids == set(tasks),
    }
    ann, validation = {}, {}
    for name in ("A", "B"):
        ann[name], validation[name] = load_annotator(
            os.path.join(LABELS, f"{label_prefix}annotator_{name}"), task_ids)

    by_table: dict[tuple, list] = collections.defaultdict(list)
    for r in row_lines:
        if usable_as_candidate(r):
            by_table[(r["ec"], r["quantity"])].append(r)
    queries: dict[str, dict] = {}
    for line in q_lines:
        q = queries.setdefault(line["query_id"], {
            "query_id": line["query_id"], "ec": line["ec"], "enzyme_name": line["enzyme_name"],
            "quantity": line["quantity"], "kind": line["kind"],
            "organism": line["query_organism"], "compound": line["query_compound"],
            "n_exact_recorded": int(line["n_rows_exact_organism_compound"]), "policy": {}})
        q["policy"][line["policy"]] = {"status": line["status"], "line": line}
    qlist = list(queries.values())
    checks["queries"] = len(qlist)
    checks["queries_missing_a_policy"] = sorted(
        q["query_id"] for q in qlist if set(q["policy"]) != set(POLICIES))

    def judgements(query_id: str, row_id: str, line: dict | None) -> dict:
        tid = task_of.get((query_id, row_id))
        a = ann["A"].get(tid) if tid else None
        b = ann["B"].get(tid) if tid else None
        return {"tool": tool_judgement(line, rows[row_id]),
                "A": judgement_from_fields(a), "B": judgement_from_fields(b),
                "consensus": judgement_from_fields(consensus_fields(a, b)),
                "task": tid, "a": a, "b": b}

    exact_mismatch, returned_without_task, exact_without_task = [], [], []
    tool_pair: dict[tuple, dict] = {}
    for q in qlist:
        exact = [r for r in by_table[(q["ec"], q["quantity"])]
                 if norm(r["organism"]) == norm(q["organism"])
                 and norm(r["compound"]) == norm(q["compound"])]
        if len(exact) != q["n_exact_recorded"]:
            exact_mismatch.append(q["query_id"])
        q["exact_rows"] = [r["row_id"] for r in exact]
        q["multi_row"] = len(exact) > 1
        q["exact_judgements"] = {}
        for r in exact:
            if (q["query_id"], r["row_id"]) not in task_of:
                exact_without_task.append(f"{q['query_id']} {r['row_id']}")
            q["exact_judgements"][r["row_id"]] = judgements(q["query_id"], r["row_id"], None)
        for p in POLICIES:
            res = q["policy"][p]
            if res["status"] == "answered":
                rid = res["line"]["row_id"]
                if (q["query_id"], rid) not in task_of:
                    returned_without_task.append(f"{q['query_id']} {p} {rid}")
                res["row_id"] = rid
                res["judgement"] = judgements(q["query_id"], rid, res["line"])
                tool_pair[(q["query_id"], rid)] = res["judgement"]["tool"]
        for rid, j in q["exact_judgements"].items():
            tool_pair.setdefault((q["query_id"], rid), j["tool"])
        q["exists_strict"] = {s: exists([j[s] for j in q["exact_judgements"].values()], strict_usable)
                              for s in SOURCES}
        q["exists_lenient"] = {s: exists([j[s] for j in q["exact_judgements"].values()], lenient_usable)
                               for s in SOURCES}
    checks["queries_whose_exact_row_count_differs_from_the_run"] = exact_mismatch
    checks["returned_rows_without_a_task"] = returned_without_task
    checks["exact_rows_without_a_task"] = exact_without_task
    checks["multi_row_queries"] = sum(1 for q in qlist if q["multi_row"])
    checks["exact_row_count_distribution"] = dict(sorted(collections.Counter(
        len(q["exact_rows"]) for q in qlist).items()))
    disagreements = []
    for tid in sorted(set(ann["A"]) & set(ann["B"])):
        diff = [f for f in FIELDS if ann["A"][tid][f] != ann["B"][tid][f]]
        if diff:
            disagreements.append({"id": tid, "query_id": pair_of[tid][0], "row_id": pair_of[tid][1],
                                  "fields": diff,
                                  "A": {f: ann["A"][tid][f] for f in FIELDS},
                                  "B": {f: ann["B"][tid][f] for f in FIELDS}})
    return {"q_lines": q_lines, "rows": rows, "tasks": tasks, "task_of": task_of, "pair_of": pair_of,
            "task_ids": task_ids, "checks": checks, "ann": ann, "validation": validation,
            "qlist": qlist, "tool_pair": tool_pair, "disagreements": disagreements}


# ------------------------------------------------------- paired C against B2 ---

def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value: binomial(b + c, 1/2)."""
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def boot_difference(first: dict, second: dict, enzymes: list[str], draws: np.ndarray) -> dict:
    """first, second: enzyme -> (k, n). Interval of rate(first) - rate(second)."""
    arr = [np.array([side.get(e, (0, 0))[i] for e in enzymes], dtype=float)
           for side in (first, second) for i in (0, 1)]
    totals = [int(a.sum()) for a in arr]
    out = {"first": totals[:2], "second": totals[2:], "difference": None, "bootstrap95": None,
           "resamples_used": 0}
    if totals[1] == 0 or totals[3] == 0:
        return out
    k1, n1, k2, n2 = (draws @ a for a in arr)
    ok = (n1 > 0) & (n2 > 0)
    lo, hi = np.percentile(k1[ok] / n1[ok] - k2[ok] / n2[ok], [2.5, 97.5])
    out.update({"difference": round(totals[0] / totals[1] - totals[2] / totals[3], 4),
                "bootstrap95": [round(float(lo), 4), round(float(hi), 4)],
                "resamples_used": int(ok.sum())})
    return out


def show_diff(d: dict) -> str:
    if d["difference"] is None:
        return "undefined"
    lo, hi = d["bootstrap95"]
    extra = "" if d["resamples_used"] == RESAMPLES else f" [{d['resamples_used']} resamples]"
    return f"{100 * d['difference']:+.1f} points ({100 * lo:+.1f} to {100 * hi:+.1f}){extra}"


def show_p(p: float) -> str:
    return f"{p:.2g}" if p < 0.1 else f"{p:.2f}"


def paired(queries: list[dict], source: str, enzymes: list[str], draws: np.ndarray) -> dict:
    """C against B2 on the answerable queries of `queries`."""
    qs = [q for q in queries if q["kind"] == "answerable"]

    def err(q, p):
        return bool(q["policy"][p]["judgement"][source]["classes"] & PROTOCOL)

    def ans(q, p):
        return q["policy"][p]["status"] == "answered"

    both = [q for q in qs if ans(q, "B2") and ans(q, "C")]
    cells = {k: [q for q in both if (err(q, "B2"), err(q, "C")) == v] for k, v in (
        ("both_error", (True, True)), ("b2_error_c_not", (True, False)),
        ("c_error_b2_not", (False, True)), ("neither_error", (False, False)))}
    only_b2 = [q for q in qs if ans(q, "B2") and not ans(q, "C")]
    b, c = len(cells["b2_error_c_not"]), len(cells["c_error_b2_not"])

    def per(qq, p):
        out = {}
        for q in qq:
            k, n = out.get(q["ec"], (0, 0))
            out[q["ec"]] = (k + err(q, p), n + 1)
        return out

    same = [q for q in both if q["policy"]["C"]["row_id"] == q["policy"]["B2"]["row_id"]]
    differ = [q for q in both if q not in same]
    use = collections.Counter((strict_usable(q["policy"]["C"]["judgement"][source]),
                               strict_usable(q["policy"]["B2"]["judgement"][source])) for q in differ)
    return {
        "queries": len(qs), "both_answered": len(both),
        **{k: len(v) for k, v in cells.items()},
        "error_rate_c": frac(sum(err(q, "C") for q in both), len(both)),
        "error_rate_b2": frac(sum(err(q, "B2") for q in both), len(both)),
        "mcnemar_exact_two_sided_p": float(f"{mcnemar_exact(b, c):.6g}"),
        "difference_both_answered": boot_difference(per(both, "C"), per(both, "B2"), enzymes, draws),
        "difference_each_policys_own_answers": boot_difference(
            per([q for q in qs if ans(q, "C")], "C"), per([q for q in qs if ans(q, "B2")], "B2"),
            enzymes, draws),
        "enzymes_with_b2_error_c_not": len({q["ec"] for q in cells["b2_error_c_not"]}),
        "enzymes_with_c_error_b2_not": len({q["ec"] for q in cells["c_error_b2_not"]}),
        "queries_b2_error_c_not": [q["query_id"] for q in cells["b2_error_c_not"]],
        "queries_c_error_b2_not": [q["query_id"] for q in cells["c_error_b2_not"]],
        "answered_by_b2_refused_by_c": len(only_b2),
        "of_those_b2_protocol_error": sum(err(q, "B2") for q in only_b2),
        "of_those_b2_usable": sum(
            strict_usable(q["policy"]["B2"]["judgement"][source]) for q in only_b2),
        "unresolved_without_definite_error": {p: sum(
            1 for q in both if q["policy"][p]["judgement"][source]["unresolved"]
            and not q["policy"][p]["judgement"][source]["classes"]) for p in ("B2", "C")},
        "same_row": len(same), "different_row": len(differ),
        "same_row_usable": sum(strict_usable(q["policy"]["C"]["judgement"][source]) for q in same),
        "different_row_both_usable": use[(True, True)],
        "different_row_only_c_usable": use[(True, False)],
        "different_row_only_b2_usable": use[(False, True)],
        "different_row_neither_usable": use[(False, False)],
        "queries_only_c_usable": [q["query_id"] for q in differ if strict_usable(
            q["policy"]["C"]["judgement"][source]) and not strict_usable(q["policy"]["B2"]["judgement"][source])],
        "queries_only_b2_usable": [q["query_id"] for q in differ if not strict_usable(
            q["policy"]["C"]["judgement"][source]) and strict_usable(q["policy"]["B2"]["judgement"][source])],
    }


def paired_md(items: list[tuple[str, dict]]) -> list[str]:
    """items: (title, paired()). The comparison and the same-row table."""
    head = "| | " + " | ".join(t for t, _ in items) + " |"
    rule = "|---|" + "---|" * len(items)
    ps = [p for _, p in items]

    def row(title, get):
        return f"| {title} | " + " | ".join(str(get(p)) for p in ps) + " |"

    out = [head, rule,
           row("answerable queries", lambda p: p["queries"]),
           row("answered by both B2 and C", lambda p: p["both_answered"]),
           row("both rows in protocol error", lambda p: p["both_error"]),
           row("B2 in error, C not (enzymes)",
               lambda p: f"{p['b2_error_c_not']} ({p['enzymes_with_b2_error_c_not']})"),
           row("C in error, B2 not (enzymes)",
               lambda p: f"{p['c_error_b2_not']} ({p['enzymes_with_c_error_b2_not']})"),
           row("neither in error", lambda p: p["neither_error"]),
           row("exact McNemar p, two-sided", lambda p: show_p(p["mcnemar_exact_two_sided_p"])),
           row("protocol-error rate, C", lambda p: show(p["error_rate_c"])),
           row("protocol-error rate, B2", lambda p: show(p["error_rate_b2"])),
           row("**C minus B2, queries both answered (cluster bootstrap 95%)**",
               lambda p: show_diff(p["difference_both_answered"])),
           row("C minus B2, each on all it answered (cluster bootstrap 95%)",
               lambda p: show_diff(p["difference_each_policys_own_answers"])),
           row("answered by B2, refused by C", lambda p: p["answered_by_b2_refused_by_c"]),
           row("of those, B2's row in protocol error / usable",
               lambda p: f"{p['of_those_b2_protocol_error']} / {p['of_those_b2_usable']}"),
           row("unresolved label counted as \"not in error\", B2 / C",
               lambda p: "{B2} / {C}".format(**p["unresolved_without_definite_error"]))]
    return out


def same_row_md(items: list[tuple[str, dict]]) -> list[str]:
    out = ["| queries | both answered | same row (usable) | different row | both usable | only C's usable | only B2's usable | neither usable |",
           "|---|---|---|---|---|---|---|---|"]
    for t, p in items:
        out.append(f"| {t} | {p['both_answered']} | {p['same_row']} ({p['same_row_usable']}) | {p['different_row']} | "
                   f"{p['different_row_both_usable']} | {p['different_row_only_c_usable']} | "
                   f"{p['different_row_only_b2_usable']} | {p['different_row_neither_usable']} |")
    return out


def risk_coverage(queries: list[dict], source: str) -> dict:
    qs = [q for q in queries if q["kind"] == "answerable"]
    out = {}
    for p in POLICIES:
        m = measures(qs, source, p)
        out[p] = {"answered": m["answered"], "protocol_error_of_answered": m["of_answered"]["protocol_error"],
                  "answered_with_usable_row_of_queries": frac(m["of_answered"]["usable_strict"]["k"], len(qs)),
                  "refusals": m["refused"]["k"], "false_refusals": m["strict"]["lost_coverage"]["k"],
                  "queries_with_usable_row": m["strict"]["queries_with_usable_row"],
                  "refusals_undetermined": m["strict"]["refusals_undetermined"]["k"]}
    return out


def risk_md(block: dict) -> list[str]:
    out = ["| policy | answered, of answerable queries | protocol error, of answered | answered with a usable row, of answerable queries | refusals | false refusals (usable row existed) | refusals, usable row undetermined |",
           "|---|---|---|---|---|---|---|"]
    for p in POLICIES:
        b = block[p]
        out.append(f"| {p} | {show(b['answered'])} | {show(b['protocol_error_of_answered'])} | "
                   f"{show(b['answered_with_usable_row_of_queries'])} | {b['refusals']} | "
                   f"{b['false_refusals']} (of {b['queries_with_usable_row']} queries with one) | "
                   f"{b['refusals_undetermined']} |")
    return out


HEADLINES = [
    ("protocol error, of answered", lambda m: m["of_answered"]["protocol_error"]),
    ("narrow (without tagged), of answered", lambda m: m["of_answered"]["narrow_error"]),
    ("widest (+ isozyme-specific), of answered", lambda m: m["of_answered"]["widest_error"]),
    ("answered, of queries", lambda m: m["answered"]),
    ("coverage (strict)", lambda m: m["strict"]["coverage"]),
    ("lost coverage, of queries with a usable row", lambda m: m["strict"]["lost_coverage"]),
    ("no usable row: answered anyway", lambda m: m["strict"]["no_usable_row_answered"]),
]


def interval_rows(block: dict, titles) -> list[str]:
    """block: policy -> title -> bootstrap(). Wilson and bootstrap side by side."""
    out = ["| rate | policy | k/n | rate | Wilson 95% | cluster bootstrap 95% | enzymes in numerator / denominator |",
           "|---|---|---|---|---|---|---|"]
    for title in titles:
        for p in POLICIES:
            b = block[p][title]
            w = wilson(b["k"], b["n"])
            t = f"**{title}**" if title == HEADLINES[0][0] else title
            extra = "" if b["resamples_used"] in (0, RESAMPLES) else f" [{b['resamples_used']} resamples]"
            out.append(f"| {t} | {p} | {b['k']}/{b['n']} | "
                       + ("-" if w is None else f"{100 * b['k'] / b['n']:.1f}%") + " | "
                       + ("-" if w is None else f"{100 * w[0]:.1f}-{100 * w[1]:.1f}") + " | "
                       + ("-" if not b["bootstrap95"] else
                          f"{100 * b['bootstrap95'][0]:.1f}-{100 * b['bootstrap95'][1]:.1f}{extra}") + " | "
                       f"{b['enzymes_with_numerator']} / {b['enzymes_with_denominator']} |")
    return out


# --------------------------------------------------------------------- main ---

def main() -> int:
    data = load_set("heldout", "", lambda r: r["in_any_organism_parse"] == "1" and r["has_compound_name"] == "1")
    supp = load_set("heldout_supplement", "supplement_", lambda r: r["has_value"] == "1")
    with open(os.path.join(RESULTS, "heldout_run_meta.json"), encoding="utf-8") as fh:
        meta = json.load(fh)
    with open(os.path.join(RESULTS, "heldout_page_enumeration.json"), encoding="utf-8") as fh:
        page = json.load(fh)["counts"]
    qlist, rows, ann, validation = data["qlist"], data["rows"], data["ann"], data["validation"]
    task_of, pair_of, task_ids, tasks = data["task_of"], data["pair_of"], data["task_ids"], data["tasks"]
    input_checks, tool_pair, disagreements = data["checks"], data["tool_pair"], data["disagreements"]
    q_lines = data["q_lines"]
    exact_mismatch = input_checks["queries_whose_exact_row_count_differs_from_the_run"]
    returned_without_task = input_checks["returned_rows_without_a_task"]
    exact_without_task = input_checks["exact_rows_without_a_task"]

    # ---- subsets -----------------------------------------------------------
    subsets: dict[str, list] = {
        "answerable queries": [q for q in qlist if q["kind"] == "answerable"],
        "multi-row queries": [q for q in qlist if q["multi_row"]],
        "single-row answerable queries": [
            q for q in qlist if q["kind"] == "answerable" and not q["multi_row"]],
    }
    for qn, title in QUANTITY_TITLE.items():
        subsets[f"{title}, answerable queries"] = [
            q for q in qlist if q["quantity"] == qn and q["kind"] == "answerable"]
        subsets[f"{title}, multi-row queries"] = [
            q for q in qlist if q["quantity"] == qn and q["multi_row"]]
    subsets["all queries"] = qlist
    for qn, title in QUANTITY_TITLE.items():
        subsets[f"{title}, all queries"] = [q for q in qlist if q["quantity"] == qn]
    subsets["unanswerable queries"] = [q for q in qlist if q["kind"] == "unanswerable"]

    results = {s: {name: {p: measures(qs, s, p) for p in POLICIES}
                   for name, qs in subsets.items()} for s in SOURCES}

    # ---- C's refusals and stated reasons ----------------------------------
    c_refusals = [q for q in qlist if q["policy"]["C"]["status"] != "answered"]
    verdict = {"yes": "lost coverage", "no": "justified", "undetermined": "undetermined"}
    reasons = {}
    for s in SOURCES:
        table = collections.Counter()
        for q in c_refusals:
            table[(q["policy"]["C"]["line"]["c_source"], q["kind"], verdict[q["exists_strict"][s]])] += 1
        reasons[s] = [{"c_source": k[0], "kind": k[1], "verdict": k[2], "queries": v}
                      for k, v in sorted(table.items())]
    reason_text = collections.Counter()
    for q in c_refusals:
        line = q["policy"]["C"]["line"]
        text = line["c_refusal_reason"]
        if line["c_source"] == "cross_species_withheld" and "withheld" in text:
            text = "Cross-species value(s) found in <organisms> but withheld: allow_cross_species=False"
        reason_text[(line["c_source"], q["kind"], text)] += 1
    c_answer_sources = dict(sorted(collections.Counter(
        (q["kind"], q["policy"]["C"]["line"]["c_source"], q["policy"]["C"]["line"]["c_row_match"],
         "cross_species=" + q["policy"]["C"]["line"]["c_cross_species"])
        for q in qlist if q["policy"]["C"]["status"] == "answered").items()))

    # ---- unanswerable ------------------------------------------------------
    unans = subsets["unanswerable queries"]
    unanswerable = {"queries": len(unans), "by_policy": {}, "by_policy_and_quantity": {}}
    for p in POLICIES:
        ans = [q for q in unans if q["policy"][p]["status"] == "answered"]
        block = {"returned_a_value": frac(len(ans), len(unans)),
                 "refused": frac(len(unans) - len(ans), len(unans)),
                 "labels_of_returned_rows": {}}
        for s in SOURCES:
            js = [q["policy"][p]["judgement"][s] for q in ans]
            block["labels_of_returned_rows"][s] = {
                "wrong_organism": sum(1 for j in js if "wrong_organism" in j["classes"]),
                "organism_match_yes": sum(
                    1 for j in js if j["labelled"] and j["fields"]["organism_match"] == "yes"),
                "organism_unresolved": sum(1 for j in js if "organism_match" in j["unresolved"]),
                "unlabelled": sum(1 for j in js if not j["labelled"]),
                "usable_strict": sum(1 for j in js if strict_usable(j)),
            }
        unanswerable["by_policy"][p] = block
        for qn, title in QUANTITY_TITLE.items():
            sub = [q for q in unans if q["quantity"] == qn]
            unanswerable["by_policy_and_quantity"][f"{p} {title}"] = frac(
                sum(1 for q in sub if q["policy"][p]["status"] == "answered"), len(sub))
    unanswerable["c_sources"] = dict(sorted(collections.Counter(
        q["policy"]["C"]["line"]["c_source"] or "(answered)" for q in unans).items()))

    # ---- agreement ---------------------------------------------------------
    tool_fields = {}
    for tid, pair in pair_of.items():
        j = tool_pair.get(pair)
        if j is not None:
            tool_fields[tid] = j["fields"]

    def agree(lmap: dict, rmap: dict, ids: set, every: int | None = None) -> dict:
        both = sorted(set(lmap) & set(rmap) & ids)
        out = {"tasks_labelled_by_both": len(both)}
        if every is not None:
            out["tasks_not_labelled_by_both"] = every - len(both)
        out["all_three_fields_equal"] = frac(
            sum(1 for i in both if all(lmap[i][f] == rmap[i][f] for f in FIELDS)), len(both))
        out.update({f: kappa([(lmap[i][f], rmap[i][f]) for i in both]) for f in FIELDS})
        return out

    returned_ids = {task_of[(q["query_id"], q["policy"][p]["row_id"])]
                    for q in qlist for p in POLICIES
                    if q["policy"][p]["status"] == "answered"
                    and (q["query_id"], q["policy"][p]["row_id"]) in task_of}
    agreement = {
        "A vs B": agree(ann["A"], ann["B"], task_ids, len(task_ids)),
        "A vs B, tasks whose row a policy returned": agree(ann["A"], ann["B"], returned_ids),
        "A vs tool": agree(ann["A"], tool_fields, task_ids, len(task_ids)),
        "B vs tool": agree(ann["B"], tool_fields, task_ids, len(task_ids)),
    }

    # ---- per enzyme and cluster bootstrap ---------------------------------
    enzymes = sorted({q["ec"] for q in qlist}, key=lambda e: [int(x) for x in e.split(".")])
    names = {q["ec"]: q["enzyme_name"] for q in qlist}
    rng = np.random.default_rng(SEED)
    draws = rng.multinomial(len(enzymes), [1 / len(enzymes)] * len(enzymes), size=RESAMPLES).astype(float)

    def per_enzyme_counts(qs: list, source: str, policy: str) -> dict:
        return {e: measures([q for q in qs if q["ec"] == e], source, policy) for e in enzymes}

    def boot_block(qs: list, source: str, heads, keep: dict | None = None) -> dict:
        out = {}
        for p in POLICIES:
            pe = per_enzyme_counts(qs, source, p)
            if keep is not None:
                keep[p] = pe
            out[p] = {title: bootstrap({e: (get(pe[e])["k"], get(pe[e])["n"]) for e in enzymes},
                                       enzymes, draws) for title, get in heads}
        return out

    per_enzyme, boot = {}, {}
    for s in SOURCES:
        per_enzyme[s], boot[s] = {}, {}
        for scope in ("answerable queries", "multi-row queries", "all queries", "unanswerable queries"):
            heads = HEADLINES if scope != "unanswerable queries" else HEADLINES[3:4]
            boot[s][scope] = boot_block(subsets[scope], s, heads,
                                        per_enzyme[s] if scope == "all queries" else None)

    # ---- paired C against B2, risk and coverage ---------------------------
    PAIR_SCOPES = (("all answerable", "answerable queries"), ("multi-row only", "multi-row queries"),
                   ("single-row only", "single-row answerable queries"))
    paired_blocks = {s: {t: paired(subsets[scope], s, enzymes, draws) for t, scope in PAIR_SCOPES}
                     for s in SOURCES}
    risk = {s: risk_coverage(qlist, s) for s in SOURCES}

    # ---- supplement --------------------------------------------------------
    s_q = supp["qlist"]
    s_ans = [q for q in s_q if q["kind"] == "answerable"]
    s_una = [q for q in s_q if q["kind"] == "unanswerable"]
    unknown_ec = sorted({q["ec"] for q in s_q} - set(enzymes))
    if unknown_ec:
        raise SystemExit(f"supplement EC numbers that are not in the main run: {unknown_ec}")
    s_multi = [q for q in s_q if q["multi_row"]]
    s_scopes = {"answerable queries": s_ans, "multi-row queries": s_multi, "all queries": s_q,
                "unanswerable queries": s_una}
    supplement = {
        "status": "post hoc; page-rule queries the main run never asked; never merged into a main rate",
        "input_checks": supp["checks"], "annotation_validation": supp["validation"],
        "annotator_disagreements": supp["disagreements"],
        "enzymes": len({q["ec"] for q in s_q}),
        "agreement_A_vs_B": agree(supp["ann"]["A"], supp["ann"]["B"], supp["task_ids"], len(supp["task_ids"])),
        "results": {s: {n: {p: measures(qs, s, p) for p in POLICIES} for n, qs in s_scopes.items()}
                    for s in SOURCES},
        "cluster_bootstrap": {s: {"answerable queries": boot_block(s_ans, s, HEADLINES)} for s in SOURCES},
        "risk_coverage": {s: risk_coverage(s_q, s) for s in SOURCES},
        "paired_c_vs_b2": {s: {"all answerable": paired(s_ans, s, enzymes, draws),
                               "multi-row only": paired(s_multi, s, enzymes, draws)} for s in SOURCES},
    }
    combined_q = subsets["answerable queries"] + s_ans
    combined = {
        "label": "main + supplement (post hoc)", "scope": "answerable queries",
        "queries": len(combined_q),
        "protocol_error": {s: {p: b[HEADLINES[0][0]] for p, b in
                               boot_block(combined_q, s, HEADLINES[:1]).items()} for s in ("A", "B")}}

    # ---- numbers quoted in the limitations --------------------------------
    c_ans = [q for q in qlist if q["policy"]["C"]["status"] == "answered"]
    pubchem = "pubchem.ncbi.nlm.nih.gov"
    pub_q = [q for q in qlist if pubchem in q["policy"]["C"]["line"]["c_hosts_failed"]]
    pub_ref = [q["query_id"] for q in pub_q if q["policy"]["C"]["status"] != "answered"]
    if len(pub_q) != meta["queries_with_a_failed_request_by_host"][pubchem]:
        raise SystemExit("PubChem-affected queries: heldout_queries.csv and heldout_run_meta.json differ")

    def cells_differ(q):
        line = q["policy"]["C"]["line"]
        return norm(line["row_organism"]) != norm(q["organism"]) or norm(line["row_compound"]) != norm(q["compound"])

    c_other_cells = [q for q in c_ans if cells_differ(q)]
    c_wrong = {c: [q["query_id"] for q in c_ans if q["kind"] == "answerable"
                   and any(c in q["policy"]["C"]["judgement"][s]["classes"] for s in ("A", "B"))]
               for c in ("wrong_organism", "wrong_compound")}
    err_enz = {p: boot["A"]["answerable queries"][p][HEADLINES[0][0]]["enzymes_with_numerator"] for p in POLICIES}
    limitations = {
        "pubchem": {"requests_made_by_the_resolver": meta["hosts_asked"][pubchem],
                    "sent": meta["hosts_asked"][pubchem] - meta["network"]["not_sent_host_refuses_this_address"],
                    "answered": meta["hosts_asked"][pubchem] - meta["network"]["not_sent_host_refuses_this_address"]
                    - sum(1 for f in meta["network_failures"] if f["host"] == pubchem),
                    "not_sent_same_refusal_returned": meta["network"]["not_sent_host_refuses_this_address"],
                    "queries_affected": len(pub_q), "of_those_answered": len(pub_q) - len(pub_ref),
                    "of_those_refused": pub_ref},
        "enumeration": {k: page[k] for k in (
            "page_rows", "page_rows_with_value", "parsed_rows", "not_yielded", "not_yielded_with_value",
            "rows_with_organism_or_compound_misread", "page_rule_answerable", "asked_answerable",
            "answerable_in_both", "page_rule_answerable_never_asked", "asked_answerable_not_page_rule",
            "tables", "tables_with_a_different_answerable_query_set")},
        "c_answers_whose_cells_are_not_the_querys": [
            {"query_id": q["query_id"], "asked": [q["organism"], q["compound"]],
             "row": [q["policy"]["C"]["line"]["row_organism"], q["policy"]["C"]["line"]["row_compound"]]}
            for q in c_other_cells],
        "c_wrong_organism_or_compound_on_answerable_queries_under_A_or_B": c_wrong,
        "enzymes_with_a_protocol_error_annotator_A_answerable": err_enz,
        "not_the_quantity_asked": NOT_THE_QUANTITY,
    }

    # ---- adjudication file -------------------------------------------------
    def label_text(fields) -> str:
        if fields is None:
            return "UNLABELLED"
        return "organism {organism_match}; compound {compound_match}; status {row_status}".format(**fields) \
            + (f"; note: {fields['note']}" if fields.get("note") else "")

    def short_label(fields) -> str:
        return "UNLABELLED" if fields is None else " / ".join(fields[f] for f in FIELDS)

    def row_text(rid: str, table: dict | None = None) -> str:
        r = (table or rows)[rid]
        return (f"`{rid}` organism: {cell(r['organism'])}; compound: {cell(r['compound'])}; "
                f"value: {cell(r['value'])} {cell(r['unit'])}; commentary: {cell(r['commentary']) or '(empty)'}; "
                f"BRENDA ref {cell(r['reference'])}; UniProt {cell(r['uniprot']) or '-'}")

    def flagged_by(j: dict) -> list[str]:
        out = []
        for name in ("A", "B"):
            jj = j[name]
            if not jj["labelled"]:
                out.append(f"{name}: unlabelled")
            elif jj["classes"] or jj["unresolved"]:
                out.append(f"{name}: " + ", ".join(sorted(jj["classes"]) +
                                                   [f"{f} unsure" for f in sorted(jj["unresolved"])]))
        return out

    def exact_lines(q: dict, table: dict, skip: str = "") -> list[str]:
        out = []
        for rid in q["exact_rows"]:
            if rid == skip:
                continue
            ej = q["exact_judgements"][rid]
            out.append(f"  - task `{ej['task']}`: {row_text(rid, table)} [A: {cell(label_text(ej['a']))}] "
                       f"[B: {cell(label_text(ej['b']))}] [tool: {table[rid]['tool_row_class']}]")
        return out

    def title_line(q: dict) -> list[str]:
        return [f"### {q['query_id']}  (EC {q['ec']} {cell(q['enzyme_name'])}, {QUANTITY_TITLE[q['quantity']]})", ""]

    def answer_block(q: dict, table: dict) -> list[str]:
        res = q["policy"]["C"]
        j, line = res["judgement"], res["line"]
        out = title_line(q) + [
            f"- Query: organism **{cell(q['organism'])}**, compound **{cell(q['compound'])}**; "
            f"{len(q['exact_rows'])} exactly-matching row(s); kind {q['kind']}.",
            f"- Row C returned, task `{j['task']}`: {row_text(res['row_id'], table)}",
            f"- Annotator A: {cell(label_text(j['a']))}",
            f"- Annotator B: {cell(label_text(j['b']))}",
            f"- Tool class: {line['tool_row_class']}"
            + (" (tool: wrong organism)" if line["tool_wrong_organism"] == "1" else "")
            + (" (tool: wrong compound)" if line["tool_wrong_compound"] == "1" else ""),
            f"- C said: source `{line['c_source']}`, row match `{line['c_row_match']}`; "
            f"chosen because: {cell(line['c_chosen_because']) or '-'}; "
            f"notes: {cell(line['c_row_notes']) or '-'}",
            f"- B2 returned: `{q['policy']['B2'].get('row_id', '(refused)')}`"]
        others = exact_lines(q, table, res["row_id"])
        if others:
            out += ["- Other exactly-matching rows:"] + others
        return out + [""]

    def refusal_block(q: dict, table: dict) -> list[str]:
        line = q["policy"]["C"]["line"]
        return title_line(q) + [
            f"- Query: organism **{cell(q['organism'])}**, compound **{cell(q['compound'])}**; kind {q['kind']}.",
            "- Usable exactly-matching row exists: "
            + "; ".join(f"{s}: {q['exists_strict'][s]}" for s in SOURCES),
            f"- C's source: `{line['c_source']}`; stated reason: {cell(line['c_refusal_reason'])}",
            f"- C's search log: {cell(line['c_search_log'])}",
            f"- B2 returned: `{q['policy']['B2'].get('row_id', '(refused)')}`",
            f"- Exactly-matching rows ({len(q['exact_rows'])}):"] + exact_lines(q, table) + [""]

    def unans_table(qs: list) -> list[str]:
        out = ["| query | EC | quantity | organism asked | compound asked | C's `source` | stated reason |",
               "|---|---|---|---|---|---|---|"]
        for q in qs:
            line = q["policy"]["C"]["line"]
            out.append(f"| `{q['query_id']}` | {q['ec']} | {QUANTITY_TITLE[q['quantity']]} | {cell(q['organism'])} | "
                       f"{cell(q['compound'])} | {line['c_source']} | {cell(line['c_refusal_reason'])} |")
        return out

    c_flagged = [q for q in c_ans if flagged_by(q["policy"]["C"]["judgement"])]
    c_lost = [q for q in c_refusals if any(q["exists_strict"][s] != "no" for s in SOURCES)]
    other_refusals = [q for q in c_refusals if q not in c_lost and q["kind"] == "answerable"]
    unans_refusals = [q for q in c_refusals if q["kind"] == "unanswerable"]
    if len(c_lost) + len(other_refusals) + len(unans_refusals) != len(c_refusals):
        raise SystemExit("policy C's refusals are not partitioned by the adjudication lists")
    kinds = collections.Counter()
    for q in c_flagged:
        for item in flagged_by(q["policy"]["C"]["judgement"]):
            for c in item.split(": ", 1)[1].split(", "):
                kinds[(item[0], c)] += 1
    # rows B1 or B2 returned (and C did not) that are not plainly usable
    base_flagged: dict[tuple, dict] = {}
    for q in qlist:
        for p in ("B2", "B1"):
            res = q["policy"][p]
            if res["status"] != "answered" or not flagged_by(res["judgement"]):
                continue
            if q["policy"]["C"].get("row_id") == res["row_id"]:
                continue
            base_flagged.setdefault((q["query_id"], res["row_id"]),
                                    {"q": q, "j": res["judgement"], "by": []})["by"].append(p)
    base_list = sorted(base_flagged.items(), key=lambda kv: "B2" not in kv[1]["by"])   # stable: B2's rows first
    blind = random.Random(SEED).sample(sorted(task_ids), BLIND_SUBSET)

    header = "id\torganism_match\tcompound_match\trow_status\tnote"
    adj = ["# Held-out benchmark: items for human adjudication", "",
           "Generated by `paper/heldout/score_heldout.py`; do not write into this file, it is overwritten.",
           "All labels shown are **provisional**: two runs of one kind of AI annotator, not checked by a human",
           "expert or against any primary paper. Row text is BRENDA's.", "",
           "## Instructions for the human biochemist", "",
           "1. **Do section 1 first and do not scroll past it until it is finished.** It lists "
           f"{BLIND_SUBSET} rows without any label or policy. Later sections show the AI labels.",
           "2. For each row answer three questions from the row text, and from the cited paper where you can",
           "   get it (BRENDA reference number given):",
           "   - `organism_match`: is the row's organism the one asked for? `yes` / `no` / `unsure`",
           "   - `compound_match`: is the row's compound the one asked for? `same` / `different` / `unsure`",
           "   - `row_status`, one of: `usable`; `variant` (mutant, truncated, chimeric); `tagged` (otherwise",
           "     unchanged enzyme with a tag); `isozyme` (a named isozyme the query did not ask for); `altered`",
           "     (immobilised, detergent, D2O, inhibitor present, and similar); `unsure`.",
           "   - `note`: free text without tabs. If the number is not the quantity asked (for example an",
           "     apparent constant in whole cells), begin the note with `not the quantity:`. If you read the",
           "     paper, write `paper read`.",
           "3. Save your answers as tab-separated text in a new folder, `paper/heldout/labels/human_adjudicator/`:",
           "   - `blind_subset.tsv` for section 1 (a template to copy is at the end of that section);",
           "   - `adjudicated.tsv` for the tasks of sections 2, 3, 4, 5, 6 and 7, same columns. An id in more than one",
           "     section needs one line only;",
           "   - `refusals.tsv` for policy C's refusals (sections 4 and 7), columns `query_id`,",
           "     `refusal_correct` (`yes` / `no` / `unsure`), `note`.",
           "4. Do not change the files of annotators A and B. The scorer does not read the human files yet.", "",
           "| section | content | items |", "|---|---|---|",
           f"| 1 | random subset, blind | {len(blind)} tasks |",
           f"| 2 | policy C's answers not plainly usable under A or B | {len(c_flagged)} queries |",
           f"| 3 | policy C's answers that are arguably not the quantity asked | {len(NOT_THE_QUANTITY)} queries |",
           f"| 4 | every refusal of policy C | {len(c_refusals)} queries |",
           f"| 5 | every difference between A and B | {len(disagreements)} tasks |",
           f"| 6 | rows B1 or B2 returned (C did not) not plainly usable under A or B | {len(base_list)} tasks |",
           f"| 7 | supplementary set: every labelled row and every refusal of C | {len(supp['task_ids'])} tasks |",
           "", f"## 1. Blind subset ({BLIND_SUBSET} tasks)", "",
           f"Drawn from the {len(task_ids)} main label tasks with Python's `random.Random({SEED}).sample` over the sorted task ids.",
           "", "| # | id | EC | enzyme | quantity | organism asked | compound asked | row organism | row compound | value | commentary | BRENDA ref |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for n, tid in enumerate(blind, 1):
        t = tasks[tid]
        adj.append(f"| {n} | `{tid}` | {t['ec']} | {cell(t['enzyme_name'])} | {t['quantity']} | {cell(t['query_organism'])} | "
                   f"{cell(t['query_compound'])} | {cell(t['row_organism'])} | {cell(t['row_compound'])} | "
                   f"{cell(t['row_value'])} | {cell(t['row_commentary']) or '(empty)'} | "
                   f"{cell(rows[pair_of[tid][1]]['reference'])} |")
    adj += ["", "Template for `blind_subset.tsv` (tab-separated):", "", "```", header]
    adj += [tid + "\t\t\t\t" for tid in blind]
    adj += ["```", "", "**End of the blind section. AI labels are shown from here on.**", "",
            f"## 2. Policy C returned a row that annotator A or B did not label plainly usable ({len(c_flagged)} queries)",
            "", "Any label other than organism yes, compound same, status usable (so tagged, isozyme-specific and",
            "\"unsure\" rows are listed too).", ""]
    for q in c_flagged:
        adj += answer_block(q, rows)
    by_id = {q["query_id"]: q for q in qlist}
    adj += [f"## 3. Policy C's answers that are arguably not the quantity asked ({len(NOT_THE_QUANTITY)} queries)", "",
            "From `AUDIT.md`, section 8. The label vocabulary has no class for them.", ""]
    for qid, why in NOT_THE_QUANTITY.items():
        adj += answer_block(by_id[qid], rows)[:-1] + [f"- Why it is listed: {why}.", ""]
    adj += [f"## 4. Every refusal of policy C ({len(c_refusals)} queries)", "",
            f"### 4a. A usable exactly-matching row exists, or may exist, under some label source ({len(c_lost)} queries)", ""]
    for q in c_lost:
        adj += refusal_block(q, rows)
    adj += [f"### 4b. Other refusals on answerable queries: no usable row under any source ({len(other_refusals)} queries)", ""]
    for q in other_refusals:
        adj += refusal_block(q, rows)
    adj += [f"### 4c. Refusals on unanswerable queries ({len(unans_refusals)} queries)", "",
            "The page has no row of that quantity for the organism asked, so there is no row to label; the question",
            "is only whether refusing was right.", ""] + unans_table(unans_refusals) + [""]

    def difference_lines(items: list, labels: dict, table: dict) -> list[str]:
        return [f"- `{d['id']}` query `{d['query_id']}`: {row_text(d['row_id'], table)} "
                f"[A: {cell(label_text(labels['A'][d['id']]))}] [B: {cell(label_text(labels['B'][d['id']]))}]"
                for d in items]

    adj += [f"## 5. Tasks on which annotators A and B differ ({len(disagreements)})", ""]
    adj += difference_lines(disagreements, ann, rows)
    adj += ["", f"## 6. Rows B1 or B2 returned that A or B did not label plainly usable ({len(base_list)} tasks)", "",
            "Rows policy C also returned are in section 2 and not repeated. B2's rows come first. Labels are",
            "organism / compound / status.", "",
            "| task | query | returned by | organism asked | compound asked | row | A | B |",
            "|---|---|---|---|---|---|---|---|"]
    for (qid, rid), item in base_list:
        q, j = item["q"], item["j"]
        adj.append(f"| `{j['task']}` | `{qid}` | {', '.join(sorted(item['by']))} | {cell(q['organism'])} | {cell(q['compound'])} | "
                   f"{row_text(rid)} | {short_label(j['a'])} | {short_label(j['b'])} |")
    s_ref = [q for q in s_q if q["policy"]["C"]["status"] != "answered"]
    s_returned = collections.defaultdict(list)
    for q in s_q:
        for p in POLICIES:
            if q["policy"][p]["status"] == "answered":
                s_returned[(q["query_id"], q["policy"][p]["row_id"])].append(p)
    s_by_id = {q["query_id"]: q for q in s_q}
    adj += ["", f"## 7. Supplementary set (post hoc; {len(s_q)} queries, {len(supp['task_ids'])} tasks)", "",
            "Page-rule queries the main run never asked (`DEVIATIONS.md`, entry 3). Every labelled row is listed.", "",
            "| task | query | returned by | organism asked | compound asked | row | A | B | A's note | B's note |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for tid, (qid, rid) in sorted(supp["pair_of"].items(), key=lambda kv: kv[1]):
        a, b = (supp["ann"][n].get(tid) for n in ("A", "B"))
        q = s_by_id[qid]
        adj.append(f"| `{tid}` | `{qid}` | {', '.join(s_returned.get((qid, rid), [])) or '-'} | {cell(q['organism'])} | "
                   f"{cell(q['compound'])} | {row_text(rid, supp['rows'])} | {short_label(a)} | {short_label(b)} | "
                   f"{cell(a and a['note'])} | {cell(b and b['note'])} |")
    adj += ["", f"### Supplement: tasks on which A and B differ ({len(supp['disagreements'])})", ""]
    adj += difference_lines(supp["disagreements"], supp["ann"], supp["rows"])
    s_ref_ans = [q for q in s_ref if q["kind"] == "answerable"]
    adj += ["", f"### Supplement: refusals of policy C on answerable queries ({len(s_ref_ans)})", ""]
    for q in s_ref_ans:
        adj += ["#" + line if line.startswith("### ") else line for line in refusal_block(q, supp["rows"])]
    s_ref_una = [q for q in s_ref if q["kind"] == "unanswerable"]
    adj += [f"### Supplement: refusals of policy C on unanswerable queries ({len(s_ref_una)})", ""]
    adj += unans_table(s_ref_una) + [""]
    with open(os.path.join(RESULTS, "heldout_for_adjudication.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(adj))

    # ---- JSON --------------------------------------------------------------
    status = ("annotator labels are provisional, AI-assigned and unadjudicated by a human expert; A and B are two "
              "runs of one kind of AI annotator, so their agreement is repeatability, not independent agreement")
    summary = {
        "generated_by": "paper/heldout/score_heldout.py",
        "label_status": status,
        "definitions": {
            "headline": "protocol_error",
            "protocol_error": sorted(PROTOCOL), "narrow_error": sorted(NARROW), "widest_error": sorted(WIDEST),
            "names_in_earlier_versions_of_this_file": {
                "narrow_error": "primary_error", "protocol_error": "primary_or_tagged",
                "widest_error": "sensitivity_error"},
            "bootstrap": {"unit": "enzyme (EC number)", "enzymes": len(enzymes),
                          "resamples": RESAMPLES, "seed": SEED, "interval": "percentile 2.5-97.5"},
        },
        "limitations": limitations,
        "input_checks": input_checks,
        "annotation_validation": validation,
        "risk_coverage_answerable": risk,
        "paired_c_vs_b2": {"note": "post hoc, not in PROTOCOL.md", **paired_blocks},
        "agreement": agreement,
        "annotator_disagreements": disagreements,
        "results": results,
        "c_refusals": {"total": len(c_refusals), "by_source_and_verdict": reasons,
                       "stated_reasons": [{"c_source": k[0], "kind": k[1], "reason": k[2], "queries": v}
                                          for k, v in sorted(reason_text.items())]},
        "c_answers_by_source": {" / ".join(k): v for k, v in c_answer_sources.items()},
        "unanswerable": unanswerable,
        "cluster_bootstrap": boot,
        "supplement": supplement,
        "main_plus_supplement_post_hoc": combined,
        "per_enzyme": {s: {e: {"enzyme_name": names[e],
                               **{p: per_enzyme[s][p][e] for p in POLICIES}} for e in enzymes}
                       for s in SOURCES},
        "adjudication": {"blind_subset_task_ids": blind,
                         "c_answers_not_plainly_usable_by_A_or_B": [q["query_id"] for q in c_flagged],
                         "c_answers_flag_counts": {f"{k[0]}: {k[1]}": v for k, v in sorted(kinds.items())},
                         "c_refusals_lost_or_undetermined_under_some_source": [q["query_id"] for q in c_lost],
                         "b1_b2_rows_not_plainly_usable_not_returned_by_c": len(base_list)},
    }
    with open(os.path.join(RESULTS, "heldout_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1, ensure_ascii=False, sort_keys=False)
        fh.write("\n")

    # ---- Markdown ----------------------------------------------------------
    pa = paired_blocks["A"]
    lim, en = limitations["pubchem"], limitations["enumeration"]
    n_ans = len(subsets["answerable queries"])

    def id_list(ids: list[str]) -> str:
        return ", ".join(f"`{i}`" for i in ids) or "none"

    def validation_table(v_by_name: dict) -> list[str]:
        out = ["| annotator | files | label lines | valid labels | missing ids | duplicated ids | unknown ids | malformed lines | unlabelled tasks |",
               "|---|---|---|---|---|---|---|---|---|"]
        for name in ("A", "B"):
            v = v_by_name[name]
            out.append(f"| {name} | {v['files']} | {v['label_lines']} | {v['valid_labels']} | {len(v['missing_ids'])} | "
                       f"{len(v['duplicated_ids'])} | {len(v['unknown_ids'])} | {len(v['malformed'])} | {len(v['unlabelled_tasks'])} |")
        out.append("")
        for name in ("A", "B"):
            v = v_by_name[name]
            for key in ("missing_ids", "duplicated_ids", "unknown_ids"):
                if v[key]:
                    out.append(f"- Annotator {name} {key.replace('_', ' ')}: {', '.join(v[key])}")
            for p in v["malformed"]:
                out.append(f"- Annotator {name} malformed: {p['file']} line {p['line']} id {p['id']}: {p['problem']}")
        return out

    def scope_section(s: str, scope: str) -> list[str]:
        qs = subsets[scope]
        ex = collections.Counter(q["exists_strict"][s] for q in qs)
        return [f"### {scope}", "",
                f"Queries: {len(qs)}; with a usable exactly-matching row: {ex['yes']}; with none: {ex['no']}; "
                f"undetermined: {ex['undetermined']}.", ""] + measure_table(results[s][scope], s) + [""]

    def split_section(s: str) -> list[str]:
        out = ["### Split by quantity and query type", "",
               "| subset | queries | usable row exists / none / undetermined | policy | answered | **protocol error**, of answered | "
               "narrow, of answered | widest, of answered | unresolved, of answered | unlabelled, of answered | coverage | "
               "lost coverage | no usable row: answered anyway |",
               "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for scope, qs in subsets.items():
            ex = collections.Counter(q["exists_strict"][s] for q in qs)
            for p in POLICIES:
                m = results[s][scope][p]
                oa = m["of_answered"]
                out.append(f"| {scope} | {len(qs)} | {ex['yes']} / {ex['no']} / {ex['undetermined']} | {p} | "
                           + " | ".join(show(x) for x in (
                               m["answered"], oa["protocol_error"], oa["narrow_error"], oa["widest_error"],
                               oa["unresolved"], oa["unlabelled"], m["strict"]["coverage"],
                               m["strict"]["lost_coverage"], m["strict"]["no_usable_row_answered"])) + " |")
        out += ["", "### Error classes by quantity (of answered)", "",
                "| quantity | queries | policy | answered | wrong organism | wrong compound | variant | tagged | altered | isozyme-specific |",
                "|---|---|---|---|---|---|---|---|---|---|"]
        for kind in ("answerable queries", "all queries"):
            for title in QUANTITY_TITLE.values():
                for p in POLICIES:
                    m = results[s][f"{title}, {kind}"][p]
                    out.append(f"| {title} | {kind.split()[0]} | {p} | {m['answered']['k']} | " + " | ".join(
                        show(m["of_answered"][c]) for c in ("wrong_organism", "wrong_compound", "variant",
                                                            "tagged", "altered", "isozyme")) + " |")
        return out + [""]

    def refusal_section(s: str) -> list[str]:
        out = ["### Policy C's refusals and its stated reasons", "",
               "| C's `source` | query kind | verdict under this label source | queries |", "|---|---|---|---|"]
        for r in reasons[s]:
            out.append(f"| {r['c_source']} | {r['kind']} | {r['verdict']} | {r['queries']} |")
        m = results[s]["all queries"]["C"]["strict"]
        return out + ["", f"Total refusals: {m['refusals']}; justified {show(m['refusals_justified'])}; "
                          f"lost coverage {show(m['refusals_lost_coverage'])}; undetermined "
                          f"{show(m['refusals_undetermined'])}.", ""]

    def per_enzyme_section(s: str) -> list[str]:
        out = [f"### {SOURCE_TITLE[s]}", "",
               "| EC | enzyme | queries | usable | B1 ans/prot/narrow/widest/unres | B2 ans/prot/narrow/widest/unres | C ans/prot/narrow/widest/unres | C refused | C lost coverage | C covered |",
               "|---|---|---|---|---|---|---|---|---|---|"]
        for e in enzymes:
            cells_ = []
            for p in POLICIES:
                m = per_enzyme[s][p][e]
                oa = m["of_answered"]
                cells_.append("/".join(str(k) for k in (
                    m["answered"]["k"], oa["protocol_error"]["k"], oa["narrow_error"]["k"],
                    oa["widest_error"]["k"], oa["unresolved"]["k"])))
            m = per_enzyme[s]["C"][e]
            und = m["strict"]["queries_undetermined"]
            out.append(f"| {e} | {cell(names[e])} | {m['queries']} | {m['strict']['queries_with_usable_row']}"
                       + (f" (u {und})" if und else "") + " | " + " | ".join(cells_)
                       + f" | {m['refused']['k']} | {m['strict']['lost_coverage']['k']} | {m['strict']['coverage']['k']} |")
        parts = []
        for key in ("protocol_error", "narrow_error"):
            parts.append(key.replace("_", " ") + " " + ", ".join(
                f"{p} {sum(1 for e in enzymes if per_enzyme[s][p][e]['of_answered'][key]['k'] > 0)}" for p in POLICIES))
        return out + ["", f"Enzymes (of {len(enzymes)}) with at least one: " + "; ".join(parts) + ".", ""]

    AGREE_HEAD = ["| pair | tasks | field | raw agreement k/n (Wilson 95%) | Cohen's kappa |", "|---|---|---|---|---|"]

    def agreement_rows(pair: str, block: dict) -> list[str]:
        out = []
        for f in FIELDS:
            k = block[f]
            out.append(f"| {pair} | {block['tasks_labelled_by_both']} | {f} | "
                       f"{show({'k': k['agree'], 'n': k['n'], 'wilson95': k.get('raw_agreement_wilson95')})} | "
                       f"{'undefined' if k['kappa'] is None else format(k['kappa'], '.3f')} |")
        return out + [f"| {pair} | {block['tasks_labelled_by_both']} | all three fields | "
                      f"{show(block['all_three_fields_equal'])} | |"]

    def differences_from_a(s: str) -> list[str]:
        """Every cell of the measure tables, answerable / multi-row / all, that differs from A's."""
        out, compared = [], 0
        for scope in ("answerable queries", "multi-row queries", "all queries"):
            for title, get in MEASURE_ROWS:
                for p in POLICIES:
                    va, vs = get(results["A"][scope][p], "A"), get(results[s][scope][p], s)
                    if va is None and vs is None:
                        continue
                    compared += 1
                    if va != vs:
                        t = [show(v) if isinstance(v, dict) else str(v) for v in (va, vs)]
                        out.append(f"| {scope} | {title.replace('*', '')} | {p} | {t[0]} | {t[1]} |")
        if not out:
            return [f"All {compared} cells of the three measure tables are the same as A's.", ""]
        return [f"{len(out)} of the {compared} cells of the three measure tables differ from A's:", "",
                f"| queries | measure | policy | A | {s} |", "|---|---|---|---|---|"] + out + [""]

    HEAD_TITLES = [t for t, _ in HEADLINES[:3]]
    REST_TITLES = [t for t, _ in HEADLINES[3:6]]
    sa = supplement["results"]["A"]["answerable queries"]
    md = ["# Held-out benchmark: scores", "",
          "Generated by `paper/heldout/score_heldout.py` from the run's CSV files and the label files.", "",
          "**The labels are provisional: assigned by an AI annotator and unadjudicated by a human expert.** A and B",
          "are two runs of the same kind of AI annotator; their agreement is repeatability, not independent",
          "confirmation. The headline error is the protocol's own class set: wrong organism, wrong compound,",
          "protein variant including tagged, altered preparation or assay.", "",
          "Order: headline, limitations, annotator A (answerable queries first, pooled queries after), annotator B",
          "and the consensus, unanswerable queries, supplementary set, supporting tables, and last the tool's own",
          "labels, which are circular for policy C.", "",
          "## Headline: annotator A, answerable queries", "",
          f"{n_ans} queries, {len(enzymes)} enzymes. B1 = naive first hit, B2 = filtered first hit, C = Caterva. "
          "Queries cluster within",
          "enzymes, so the cluster bootstrap is the interval to quote; Wilson treats queries as independent. For a rate of",
          "0/n or n/n the bootstrap interval collapses to a point and only Wilson is informative.", ""]
    md += interval_rows(boot["A"]["answerable queries"], HEAD_TITLES + REST_TITLES)
    md += ["", "### Coverage against risk (answerable queries)", ""] + risk_md(risk["A"])
    d = pa["all answerable"]
    md += ["", "### C against B2, paired by query (answerable queries)", "",
           "Post hoc: this comparison is not in `PROTOCOL.md`. The McNemar test treats queries as independent; the",
           "cluster bootstrap does not.", ""]
    md += paired_md([(t, pa[t]) for t, _ in PAIR_SCOPES])
    md += ["", f"- B2 in error, C not: {id_list(d['queries_b2_error_c_not'])}.",
           f"- C in error, B2 not: {id_list(d['queries_c_error_b2_not'])}.", "",
           "### Does C return the same row as B2?", ""]
    md += same_row_md([(t, pa[t]) for t, _ in PAIR_SCOPES])
    md += ["", "\"Usable\" is A's strict label, so tagged and isozyme-specific rows are not usable here.", "",
           f"- Only C's row usable: {id_list(d['queries_only_c_usable'])}.",
           f"- Only B2's row usable: {id_list(d['queries_only_b2_usable'])}.", "",
           "## Limitations of this run", "",
           "1. **Labels.** Provisional, AI-assigned, unadjudicated by a human expert.",
           f"2. **PubChem was unavailable.** It refused this network: of {lim['requests_made_by_the_resolver']} requests the resolver made, "
           f"{lim['sent']} was sent and refused,",
           f"   {lim['not_sent_same_refusal_returned']} were handed the same refusal unsent, {lim['answered']} were answered. "
           f"{lim['queries_affected']} policy C queries were affected ({lim['of_those_answered']} answered, "
           f"{len(lim['of_those_refused'])} refused: {id_list(lim['of_those_refused'])}).",
           "   Whether any answer would change with PubChem working is not known.",
           "3. **Queries came from the parser's rows, not from the page** (`DEVIATIONS.md`, entry 3). Caterva's parser did not",
           f"   yield {en['not_yielded_with_value']} of the {en['page_rows_with_value']} page rows that carry a value, and misread the organism or compound cell of",
           f"   {en['rows_with_organism_or_compound_misread']} rows. Of the {en['page_rule_answerable']} answerable queries the page rule gives, {en['page_rule_answerable_never_asked']} were never asked; "
           f"{en['asked_answerable_not_page_rule']} of the {en['asked_answerable']} asked are not",
           "   page-rule queries. This favours policy C. The missing queries are in the supplementary set below.",
           "4. **Name resolution is barely tested.** Queries use the page's own spelling. B2 returns only rows whose organism and",
           "   compound cells equal the query's, so on answerable queries it cannot return a wrong organism or compound by",
           f"   construction. C also accepts names it takes for the same compound or organism: {len(c_other_cells)} of its {len(c_ans)} answers have a",
           "   cell that is not the query's "
           + "(" + "; ".join(
               f"`{x['query_id']}`: asked {cell(' / '.join(x['asked']))}, row {cell(' / '.join(x['row']))}"
               for x in limitations["c_answers_whose_cells_are_not_the_querys"]) + ").",
           f"   On answerable queries A or B labels C's row wrong organism in {len(c_wrong['wrong_organism'])} and wrong compound in "
           f"{len(c_wrong['wrong_compound'])}: {id_list(c_wrong['wrong_compound'])}.",
           "   User-typed synonyms and common names were not asked.",
           f"5. **Few enzymes carry the errors.** Under A, on answerable queries, C's protocol errors come from {err_enz['C']} of {len(enzymes)} enzymes and",
           f"   B2's from {err_enz['B2']}.",
           f"6. **{len(NOT_THE_QUANTITY)} C answers are arguably not the quantity asked** (`AUDIT.md`, section 8); the vocabulary has no class for them,",
           "   and they are not counted as errors: " + "; ".join(
               f"`{k}`, {v} (A: {short_label(by_id[k]['policy']['C']['judgement']['a'])})"
               for k, v in NOT_THE_QUANTITY.items()) + ".",
           "7. **Eligibility was decided with Caterva's own parser** (at least 10 Km rows read), so the sample leans toward pages",
           "   that parser reads well.", "",
           "## Definitions", "",
           "- **Protocol error (headline)**: wrong organism, wrong compound, variant, tagged, or altered preparation/assay.",
           "- **Narrow** (secondary): the same without tagged rows. **Widest** (secondary): protocol error plus",
           "  isozyme-specific rows, which the protocol does not name. An earlier version of this file printed the narrow",
           "  line as its \"primary error\" (`DEVIATIONS.md`, entry 4).",
           "- **Usable row** (strict): labelled, every field definite, organism yes, compound same, status usable.",
           "  Lenient lines count tagged and isozyme-specific rows as usable.",
           "- **Unresolved**: a field marked \"unsure\", or (consensus) a field on which A and B differ.",
           "  **Unlabelled**: no valid label. Both stay in the denominators and have their own lines.",
           "- **Exactly-matching rows** of a query: parsed rows whose organism and compound cells equal the",
           "  query's (case-insensitive, whitespace-normalised). **Multi-row query**: more than one such row.",
           "- **Coverage**: queries answered with a usable row / queries with at least one usable",
           "  exactly-matching row. A refusal is **justified** if no exactly-matching row is usable, **lost",
           "  coverage** (a false refusal) if one is, **undetermined** if none is usable but one is unresolved or unlabelled.",
           "- Intervals are 95%: Wilson for each k/n; cluster bootstrap = the "
           f"{len(enzymes)} enzymes resampled with replacement, {RESAMPLES}",
           f"  times, seed {SEED}, percentile interval.", "",
           f"## {SOURCE_TITLE['A']}: full tables", ""]
    md += scope_section("A", "answerable queries") + scope_section("A", "multi-row queries")
    md += ["Cluster bootstrap, multi-row queries:", ""]
    md += interval_rows(boot["A"]["multi-row queries"], HEAD_TITLES + REST_TITLES) + [""]
    md += ["### All queries pooled (answerable and unanswerable)", "",
           f"Pools the {len(unans)} unanswerable queries, on which B2 and C behave alike.", ""]
    md += interval_rows(boot["A"]["all queries"], HEAD_TITLES + REST_TITLES) + [""]
    md += scope_section("A", "all queries") + split_section("A") + refusal_section("A")

    md += ["## Annotator B and the consensus: differences from A", "",
           "B is a second run of the same kind of AI annotator. Full tables for every source are in",
           "`heldout_summary.json`.", ""]
    for s in ("B", "consensus"):
        md += [f"### {SOURCE_TITLE[s]}", "", "Answerable queries:", ""]
        md += interval_rows(boot[s]["answerable queries"], HEAD_TITLES) + [""]
        same = all({k: v for k, v in paired_blocks[s][t].items()} == pa[t] for t, _ in PAIR_SCOPES)
        md += [f"The paired comparison with B2 and the same-row table are {'identical to' if same else 'NOT identical to'} A's.", ""]
        if not same:
            md += paired_md([(t, paired_blocks[s][t]) for t, _ in PAIR_SCOPES]) + [""]
        md += differences_from_a(s)

    md += ["### Repeatability of the AI annotator (A against B)", "",
           "Two runs of one kind of reader with one written guide. High values show that the reader repeats itself, not",
           "that the labels are right. \"unsure\" is a category of its own.", ""] + AGREE_HEAD
    for pair in ("A vs B", "A vs B, tasks whose row a policy returned"):
        md += agreement_rows(pair, agreement[pair])
    md += ["", "row_status cross-tabulation (A / B: tasks): " + "; ".join(
        f"{k}: {v}" for k, v in agreement["A vs B"]["row_status"]["confusion"].items()) + ".", "",
        f"Tasks on which A and B differ in at least one field: {len(disagreements)} "
        "(listed in `heldout_for_adjudication.md`, section 5).", ""]

    ann_sources = [s for s in SOURCES if s != "tool"]
    md += ["## Unanswerable queries", "",
           f"{len(unans)} queries: an organism with no row of that quantity on the page. The correct behaviour is to return no value.",
           "", "| policy | returned a value anyway | refused | Km | kcat | Ki |", "|---|---|---|---|---|---|"]
    for p in POLICIES:
        b = unanswerable["by_policy"][p]
        md.append(f"| {p} | {show(b['returned_a_value'])} | {show(b['refused'])} | " + " | ".join(
            show(unanswerable["by_policy_and_quantity"][f"{p} {t}"]) for t in QUANTITY_TITLE.values()) + " |")
    md += ["", "(Km / kcat / Ki columns: returned a value anyway.) B1 ignores the organism by definition.", "",
           "Labels of the rows returned on unanswerable queries:", "",
           "| policy | label source | rows returned | wrong organism | organism labelled as matching | organism unresolved | unlabelled | usable (strict) |",
           "|---|---|---|---|---|---|---|---|"]
    for p in POLICIES:
        b = unanswerable["by_policy"][p]
        for s in ann_sources:
            x = b["labels_of_returned_rows"][s]
            md.append(f"| {p} | {s} | {b['returned_a_value']['k']} | {x['wrong_organism']} | {x['organism_match_yes']} | "
                      f"{x['organism_unresolved']} | {x['unlabelled']} | {x['usable_strict']} |")
    md += ["", "Policy C's `source` on unanswerable queries: "
           + "; ".join(f"{k}: {v}" for k, v in unanswerable["c_sources"].items()) + ".", ""]

    sc = supp["checks"]
    md += ["## Supplementary set (post hoc, not part of any rate above)", "",
           f"The {len(s_q)} page-rule queries the main run never asked ({len(s_ans)} answerable, {len(s_una)} unanswerable), from {supplement['enzymes']} enzymes",
           "(`DEVIATIONS.md`, entry 3). They were specified and run after the main results were seen, and the audit had already",
           "read C's answers to the answerable ones. B1 and B2 work here on the rows of the page reader, because",
           "Caterva's parser does not yield or misreads many of the rows. Too few queries for a firm rate.", "",
           f"Label tasks: {len(supp['task_ids'])}; index ids equal batch ids: {sc['index_ids_equal_batch_ids']}; returned rows without a task: "
           f"{len(sc['returned_rows_without_a_task'])}; exactly-matching rows without a task: {len(sc['exact_rows_without_a_task'])}; "
           f"queries whose exactly-matching row count differs from the run's: {len(sc['queries_whose_exact_row_count_differs_from_the_run'])}.", ""]
    md += validation_table(supp["validation"])
    md += [f"A and B give the same labels on {show(supplement['agreement_A_vs_B']['all_three_fields_equal'])} of the tasks.", ""]
    for s in ("A", "B"):
        md += [f"### Supplement, annotator {s}, answerable queries", ""]
        md += interval_rows(supplement["cluster_bootstrap"][s]["answerable queries"], HEAD_TITLES + REST_TITLES) + [""]
        md += risk_md(supplement["risk_coverage"][s]) + [""]
        sp = supplement["paired_c_vs_b2"][s]
        items = [("all answerable", sp["all answerable"]), ("multi-row only", sp["multi-row only"])]
        md += paired_md(items) + [""] + same_row_md(items) + [""]
        md += [f"- B2 in error, C not: {id_list(sp['all answerable']['queries_b2_error_c_not'])}.",
               f"- C in error, B2 not: {id_list(sp['all answerable']['queries_c_error_b2_not'])}.", ""]
        md += measure_table(supplement["results"][s]["answerable queries"], s) + [""]
    md += ["### Supplement, unanswerable queries", "", "| policy | returned a value anyway |", "|---|---|"]
    for p in POLICIES:
        md.append(f"| {p} | {show(supplement['results']['A']['unanswerable queries'][p]['answered'])} |")
    md += ["", "### Sensitivity line: main + supplement (post hoc)", "",
           f"Protocol error, of answered, {combined['queries']} answerable queries (cluster bootstrap 95%). Annotator A; "
           + ("B gives the same counts." if all(
               (combined["protocol_error"]["A"][p]["k"], combined["protocol_error"]["A"][p]["n"])
               == (combined["protocol_error"]["B"][p]["k"], combined["protocol_error"]["B"][p]["n"]) for p in POLICIES)
              else "B: " + ", ".join(f"{p} {show_boot(combined['protocol_error']['B'][p])}" for p in POLICIES) + "."),
           "", "| | B1 | B2 | C |", "|---|---|---|---|",
           "| main + supplement (post hoc) | " + " | ".join(
               show_boot(combined["protocol_error"]["A"][p]) for p in POLICIES) + " |", ""]

    md += ["## Supporting tables", "", "### Inputs and validation (main run)", "",
           f"- Queries: {len(qlist)} ({n_ans} answerable, {len(unans)} unanswerable); "
           f"policy lines: {len(q_lines)}; parsed rows: {len(rows)}; enzymes: {len(enzymes)}.",
           f"- Label tasks: {len(task_ids)} (index) / {len(tasks)} (batch files); ids unique: "
           f"{input_checks['index_ids_unique']}; index ids equal batch ids: {input_checks['index_ids_equal_batch_ids']}.",
           f"- Queries whose recomputed exactly-matching row count differs from the run's: {len(exact_mismatch)}"
           + (f" ({', '.join(exact_mismatch)})" if exact_mismatch else "") + ".",
           f"- Returned rows without a label task: {len(returned_without_task)}"
           + (f" ({'; '.join(returned_without_task)})" if returned_without_task else "") + ".",
           f"- Exactly-matching rows without a label task: {len(exact_without_task)}"
           + (f" ({'; '.join(exact_without_task)})" if exact_without_task else "") + ".",
           "- Exactly-matching rows per query (rows: queries): "
           + ", ".join(f"{k}: {v}" for k, v in input_checks["exact_row_count_distribution"].items()) + ".",
           f"- Multi-row queries: {input_checks['multi_row_queries']}.", ""]
    md += validation_table(validation)
    md += ["Label values (valid labels only):", "", "| field | value | A | B |", "|---|---|---|---|"]
    for f in FIELDS:
        for value in VOCAB[f]:
            md.append(f"| {f} | {value} | {validation['A']['value_counts'][f].get(value, 0)} | "
                      f"{validation['B']['value_counts'][f].get(value, 0)} |")
    md += ["", f"Non-empty notes: A {validation['A']['notes_non_empty']}, B {validation['B']['notes_non_empty']}.", "",
           "### Policy C's stated refusal reasons (label-independent)", "",
           "Cross-species reasons differ only in the organisms named and are pooled.", "",
           "| C's `source` | query kind | stated reason | queries |", "|---|---|---|---|"]
    for (src, kind, text), v in sorted(reason_text.items()):
        md.append(f"| {src} | {kind} | {cell(text)} | {v} |")
    md += ["", "Policy C's answers by source (kind / source / row match / cross-species flag: queries): "
           + "; ".join(f"{' / '.join(k)}: {v}" for k, v in c_answer_sources.items()) + ".", "",
           "### Items for adjudication", "",
           f"- Policy C answers that A or B did not label plainly usable: {len(c_flagged)} queries "
           "(by annotator and label: " + "; ".join(f"{k[0]} {k[1]}: {v}" for k, v in sorted(kinds.items())) + ").",
           f"- Policy C refusals that are lost coverage or undetermined under at least one label source: {len(c_lost)} queries.",
           f"- Tasks on which A and B differ: {len(disagreements)} (main), {len(supp['disagreements'])} (supplement).",
           f"- Blind random subset for the human adjudicator: {len(blind)} tasks.",
           "- All are listed with the row text in `paper/results/heldout_for_adjudication.md`.", "",
           "## Per-enzyme counts, annotator labels", "",
           "Per policy: answered / protocol errors / narrow / widest / unresolved. \"usable\" = queries with a usable",
           "exactly-matching row (u = undetermined). B and the consensus are in the JSON file.", ""]
    md += per_enzyme_section("A")

    md += ["## Tool labels (circular for policy C)", "",
           "**Do not quote these as a result for policy C.** The labels are Caterva's own row classifiers, the same code that",
           "chooses policy C's rows, so C scores well on them by construction. Reported because the protocol asks for them.", "",
           "Tool classes: variant = `tool_variant_mutant`; isozyme-specific = `tool_variant_isozyme`; altered =",
           "`tool_altered_prep`; tagged = `tool_construct`, the nearest tool class (it also covers isolated domains, fusions",
           "and added cosolvent). Tool flags are not exclusive.", "",
           "### Cluster bootstrap, answerable queries (circular for C)", ""]
    md += interval_rows(boot["tool"]["answerable queries"], HEAD_TITLES + REST_TITLES) + [""]
    md += scope_section("tool", "answerable queries") + scope_section("tool", "multi-row queries")
    md += ["Pooled queries, Wilson and cluster bootstrap (circular for C):", ""]
    md += interval_rows(boot["tool"]["all queries"], HEAD_TITLES + REST_TITLES) + [""]
    md += scope_section("tool", "all queries") + split_section("tool") + refusal_section("tool")
    md += ["### Agreement of the annotators with the tool labels", "",
           "For the tool, organism_match and compound_match are its wrong-organism / wrong-compound flags (not set for an",
           "exactly-matching row no policy returned), and row_status is its row class mapped as above (classes \"predicted\"",
           "and \"flagged\" have no annotator counterpart and count as disagreement).", ""] + AGREE_HEAD
    for pair in ("A vs tool", "B vs tool"):
        md += agreement_rows(pair, agreement[pair])
    md += ["", "row_status cross-tabulations (annotator label / tool label: tasks):", ""]
    for pair in ("A vs tool", "B vs tool"):
        md.append(f"- {pair}: " + "; ".join(
            f"{k}: {v}" for k, v in agreement[pair]["row_status"]["confusion"].items()))
    md += [""] + per_enzyme_section("tool")
    with open(os.path.join(RESULTS, "heldout_summary.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md))

    print(f"queries {len(qlist)}; tasks {len(task_ids)}; "
          f"A valid {validation['A']['valid_labels']}; B valid {validation['B']['valid_labels']}; "
          f"supplement queries {len(s_q)}; tasks {len(supp['task_ids'])}; "
          f"A valid {supp['validation']['A']['valid_labels']}; B valid {supp['validation']['B']['valid_labels']}; "
          f"C answers for adjudication {len(c_flagged)}; C refusals {len(c_refusals)}; "
          f"A/B disagreements {len(disagreements)} + {len(supp['disagreements'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
