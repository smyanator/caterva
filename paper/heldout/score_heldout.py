#!/usr/bin/env python3
"""Score the held-out benchmark (PROTOCOL.md, "Labels and scores").

Reads only files on disk; calls no Caterva code and no network.

    paper/results/heldout_queries.csv     one line per (query, policy)
    paper/results/heldout_rows.csv        every parsed row, with the tool labels
    paper/heldout/labels/tasks/           the label tasks (one per (query, row))
    paper/heldout/labels/task_index.tsv   task id -> (query_id, row_id)
    paper/heldout/labels/annotator_A/     independent provisional labels, A
    paper/heldout/labels/annotator_B/     independent provisional labels, B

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

    primary error      wrong organism, wrong compound, variant or altered.
                       Tagged and isozyme-specific rows are reported in their
                       own lines and are NOT in the primary error rate.
    primary + tagged   PROTOCOL.md lists "tagged" under protein variant; this
                       line is the protocol's wording.
    sensitivity        primary + tagged + isozyme-specific.
    any tool flag      tool source only: sensitivity + predicted + flagged.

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

INTERVALS
    Wilson 95% score interval for every k/n.
    Cluster bootstrap: the 39 enzymes are resampled with replacement, 10,000
    times, seed 20261224; the rate is recomputed as (sum of numerators) /
    (sum of denominators) over the resampled enzymes; the interval is the
    2.5th to 97.5th percentile. Resamples with a zero denominator are left
    out and counted.

Nothing in this file decides whether a label is right.
"""
from __future__ import annotations

import collections
import csv
import glob
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PAPER = os.path.dirname(HERE)
RESULTS = os.path.join(PAPER, "results")
LABELS = os.path.join(HERE, "labels")

SEED = 20261224
RESAMPLES = 10_000

POLICIES = ("B1", "B2", "C")
SOURCES = ("tool", "A", "B", "consensus")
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
PRIMARY = {"wrong_organism", "wrong_compound", "variant", "altered"}
PROTOCOL = PRIMARY | {"tagged"}
SENSITIVITY = PROTOCOL | {"isozyme"}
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


def load_annotator(name: str, task_ids: set[str]) -> tuple[dict, dict]:
    """(labels, validation). labels: task id -> {field: value, "note": str}
    for ids that occur exactly once with every field inside the vocabulary.
    Everything else is listed in validation and left unlabelled."""
    folder = os.path.join(LABELS, f"annotator_{name}")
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
    oa["primary_error"] = frac(sum(1 for _, j in js if j["classes"] & PRIMARY), na)
    oa["primary_or_tagged"] = frac(sum(1 for _, j in js if j["classes"] & PROTOCOL), na)
    oa["sensitivity_error"] = frac(sum(1 for _, j in js if j["classes"] & SENSITIVITY), na)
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
    ("tagged, of answered (not in primary)", lambda m, s: m["of_answered"]["tagged"]),
    ("isozyme-specific, of answered (not in primary)", lambda m, s: m["of_answered"]["isozyme"]),
    ("predicted value, of answered (tool only)", lambda m, s: m["of_answered"].get("predicted")),
    ("parser-flagged row, of answered (tool only)", lambda m, s: m["of_answered"].get("flagged")),
    ("PRIMARY ERROR (wrong organism / wrong compound / variant / altered), of answered",
     lambda m, s: m["of_answered"]["primary_error"]),
    ("sensitivity: primary + tagged (protocol wording), of answered",
     lambda m, s: m["of_answered"]["primary_or_tagged"]),
    ("sensitivity: primary + tagged + isozyme-specific, of answered",
     lambda m, s: m["of_answered"]["sensitivity_error"]),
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


# --------------------------------------------------------------------- main ---

def main() -> int:
    q_lines = read_csv(os.path.join(RESULTS, "heldout_queries.csv"))
    row_lines = read_csv(os.path.join(RESULTS, "heldout_rows.csv"))
    index = read_tsv(os.path.join(LABELS, "task_index.tsv"))
    tasks: dict[str, dict] = {}
    for path in sorted(glob.glob(os.path.join(LABELS, "tasks", "*.tsv"))):
        for t in read_tsv(path):
            tasks[t["id"]] = t
    rows = {r["row_id"]: r for r in row_lines}
    task_of = {(t["query_id"], t["row_id"]): t["id"] for t in index}
    pair_of = {t["id"]: (t["query_id"], t["row_id"]) for t in index}
    task_ids = set(pair_of)

    input_checks = {
        "query_lines": len(q_lines), "rows": len(rows), "tasks_in_index": len(index),
        "tasks_in_batch_files": len(tasks),
        "index_ids_unique": len(task_ids) == len(index),
        "index_ids_equal_batch_ids": task_ids == set(tasks),
    }

    ann, validation = {}, {}
    for name in ("A", "B"):
        ann[name], validation[name] = load_annotator(name, task_ids)

    # ---- queries -----------------------------------------------------------
    by_table: dict[tuple, list] = collections.defaultdict(list)
    for r in row_lines:
        if r["in_any_organism_parse"] == "1" and r["has_compound_name"] == "1":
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
    input_checks["queries"] = len(qlist)
    input_checks["queries_missing_a_policy"] = sorted(
        q["query_id"] for q in qlist if set(q["policy"]) != set(POLICIES))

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
    input_checks["queries_whose_exact_row_count_differs_from_the_run"] = exact_mismatch
    input_checks["returned_rows_without_a_task"] = returned_without_task
    input_checks["exact_rows_without_a_task"] = exact_without_task
    input_checks["multi_row_queries"] = sum(1 for q in qlist if q["multi_row"])
    input_checks["exact_row_count_distribution"] = dict(sorted(collections.Counter(
        len(q["exact_rows"]) for q in qlist).items()))

    # ---- subsets -----------------------------------------------------------
    subsets: dict[str, list] = {
        "all queries": qlist,
        "answerable queries": [q for q in qlist if q["kind"] == "answerable"],
        "unanswerable queries": [q for q in qlist if q["kind"] == "unanswerable"],
    }
    for qn, title in QUANTITY_TITLE.items():
        subsets[f"{title}, all queries"] = [q for q in qlist if q["quantity"] == qn]
        subsets[f"{title}, answerable queries"] = [
            q for q in qlist if q["quantity"] == qn and q["kind"] == "answerable"]
    subsets["multi-row queries"] = [q for q in qlist if q["multi_row"]]
    for qn, title in QUANTITY_TITLE.items():
        subsets[f"{title}, multi-row queries"] = [
            q for q in qlist if q["quantity"] == qn and q["multi_row"]]
    subsets["single-row answerable queries"] = [
        q for q in qlist if q["kind"] == "answerable" and not q["multi_row"]]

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
    agreement = {}
    for left, right, lmap, rmap in (("A", "B", ann["A"], ann["B"]),
                                    ("A", "tool", ann["A"], tool_fields),
                                    ("B", "tool", ann["B"], tool_fields)):
        both = sorted(set(lmap) & set(rmap))
        agreement[f"{left} vs {right}"] = {
            "tasks_labelled_by_both": len(both),
            "tasks_not_labelled_by_both": len(task_ids) - len(both),
            "all_three_fields_equal": frac(
                sum(1 for i in both if all(lmap[i][f] == rmap[i][f] for f in FIELDS)), len(both)),
            **{f: kappa([(lmap[i][f], rmap[i][f]) for i in both]) for f in FIELDS}}
    returned_ids = {task_of[(q["query_id"], q["policy"][p]["row_id"])]
                    for q in qlist for p in POLICIES
                    if q["policy"][p]["status"] == "answered"
                    and (q["query_id"], q["policy"][p]["row_id"]) in task_of}
    both = sorted(set(ann["A"]) & set(ann["B"]) & returned_ids)
    agreement["A vs B, tasks whose row a policy returned"] = {
        "tasks_labelled_by_both": len(both),
        "all_three_fields_equal": frac(
            sum(1 for i in both if all(ann["A"][i][f] == ann["B"][i][f] for f in FIELDS)), len(both)),
        **{f: kappa([(ann["A"][i][f], ann["B"][i][f]) for i in both]) for f in FIELDS}}
    disagreements = []
    for tid in sorted(set(ann["A"]) & set(ann["B"])):
        diff = [f for f in FIELDS if ann["A"][tid][f] != ann["B"][tid][f]]
        if diff:
            disagreements.append({"id": tid, "query_id": pair_of[tid][0], "row_id": pair_of[tid][1],
                                  "fields": diff,
                                  "A": {f: ann["A"][tid][f] for f in FIELDS},
                                  "B": {f: ann["B"][tid][f] for f in FIELDS}})

    # ---- per enzyme and cluster bootstrap ---------------------------------
    enzymes = sorted({q["ec"] for q in qlist}, key=lambda e: [int(x) for x in e.split(".")])
    names = {q["ec"]: q["enzyme_name"] for q in qlist}
    rng = np.random.default_rng(SEED)
    draws = rng.multinomial(len(enzymes), [1 / len(enzymes)] * len(enzymes), size=RESAMPLES).astype(float)

    def per_enzyme_counts(qs: list, source: str, policy: str) -> dict:
        out = {}
        for e in enzymes:
            m = measures([q for q in qs if q["ec"] == e], source, policy)
            out[e] = m
        return out

    HEADLINES = [
        ("answered, of queries", lambda m: m["answered"]),
        ("primary error, of answered", lambda m: m["of_answered"]["primary_error"]),
        ("primary + tagged + isozyme-specific, of answered",
         lambda m: m["of_answered"]["sensitivity_error"]),
        ("coverage (strict)", lambda m: m["strict"]["coverage"]),
        ("lost coverage, of queries with a usable row", lambda m: m["strict"]["lost_coverage"]),
        ("no usable row: answered anyway", lambda m: m["strict"]["no_usable_row_answered"]),
    ]
    per_enzyme, boot = {}, {}
    for s in SOURCES:
        per_enzyme[s], boot[s] = {}, {}
        for scope in ("all queries", "multi-row queries", "unanswerable queries"):
            boot[s][scope] = {}
            for p in POLICIES:
                pe = per_enzyme_counts(subsets[scope], s, p)
                if scope == "all queries":
                    per_enzyme[s][p] = pe
                heads = HEADLINES if scope != "unanswerable queries" else HEADLINES[:1]
                boot[s][scope][p] = {
                    title: bootstrap({e: (get(pe[e])["k"], get(pe[e])["n"]) for e in enzymes},
                                     enzymes, draws)
                    for title, get in heads}

    # ---- adjudication lists -----------------------------------------------
    def label_text(fields) -> str:
        if fields is None:
            return "UNLABELLED"
        return "organism {organism_match}; compound {compound_match}; status {row_status}".format(**fields) \
            + (f"; note: {fields['note']}" if fields.get("note") else "")

    def row_text(rid: str) -> str:
        r = rows[rid]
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

    c_flagged = []
    for q in qlist:
        res = q["policy"]["C"]
        if res["status"] != "answered":
            continue
        j = res["judgement"]
        if any(j[n]["classes"] or j[n]["unresolved"] or not j[n]["labelled"] for n in ("A", "B")):
            c_flagged.append(q)
    c_lost = [q for q in c_refusals if any(q["exists_strict"][s] != "no" for s in SOURCES)]

    adj = ["# Held-out benchmark: items for human adjudication", "",
           "Generated by `paper/heldout/score_heldout.py`. The annotator labels are provisional and",
           "unadjudicated; nothing below has been checked against a primary paper. Row text is",
           "BRENDA's, as parsed into `paper/results/heldout_rows.csv`.", "",
           f"## 1. Policy C returned a row that annotator A or B did not label plainly usable ({len(c_flagged)} queries)",
           "",
           "Listed when either annotator gave the returned row any label other than organism yes,",
           "compound same, status usable (so tagged, isozyme-specific and \"unsure\" rows are listed too).",
           ""]
    kinds = collections.Counter()
    for q in c_flagged:
        res = q["policy"]["C"]
        j, line = res["judgement"], res["line"]
        for item in flagged_by(j):
            for c in item.split(": ", 1)[1].split(", "):
                kinds[(item[0], c)] += 1
        adj += [f"### {q['query_id']}  (EC {q['ec']} {cell(q['enzyme_name'])}, {QUANTITY_TITLE[q['quantity']]})",
                "",
                f"- Query: organism **{cell(q['organism'])}**, compound **{cell(q['compound'])}**; "
                f"{len(q['exact_rows'])} exactly-matching row(s); kind {q['kind']}.",
                f"- Row C returned: {row_text(res['row_id'])}",
                f"- Annotator A: {cell(label_text(j['a']))}",
                f"- Annotator B: {cell(label_text(j['b']))}",
                f"- Tool class: {line['tool_row_class']}"
                + (" (tool: wrong organism)" if line["tool_wrong_organism"] == "1" else "")
                + (" (tool: wrong compound)" if line["tool_wrong_compound"] == "1" else ""),
                f"- C said: source `{line['c_source']}`, row match `{line['c_row_match']}`; "
                f"chosen because: {cell(line['c_chosen_because']) or '-'}; "
                f"notes: {cell(line['c_row_notes']) or '-'}",
                f"- B2 returned: `{q['policy']['B2'].get('row_id', '(refused)')}`"]
        others = [rid for rid in q["exact_rows"] if rid != res["row_id"]]
        if others:
            adj.append("- Other exactly-matching rows:")
            for rid in others:
                ej = q["exact_judgements"][rid]
                adj.append(f"  - {row_text(rid)} [A: {cell(label_text(ej['a']))}] "
                           f"[B: {cell(label_text(ej['b']))}] [tool: {rows[rid]['tool_row_class']}]")
        adj.append("")
    adj += [f"## 2. Policy C refused although a usable exactly-matching row exists, or may exist, under some label source ({len(c_lost)} queries)",
            "",
            "Listed when, for the tool labels, annotator A, annotator B or the consensus, the query's",
            "usable-row status is \"yes\" (lost coverage) or \"undetermined\".", ""]
    for q in c_lost:
        line = q["policy"]["C"]["line"]
        adj += [f"### {q['query_id']}  (EC {q['ec']} {cell(q['enzyme_name'])}, {QUANTITY_TITLE[q['quantity']]})",
                "",
                f"- Query: organism **{cell(q['organism'])}**, compound **{cell(q['compound'])}**; kind {q['kind']}.",
                "- Usable exactly-matching row exists: "
                + "; ".join(f"{s}: {q['exists_strict'][s]}" for s in SOURCES),
                f"- C's source: `{line['c_source']}`; stated reason: {cell(line['c_refusal_reason'])}",
                f"- C's search log: {cell(line['c_search_log'])}",
                f"- B2 returned: `{q['policy']['B2'].get('row_id', '(refused)')}`",
                f"- Exactly-matching rows ({len(q['exact_rows'])}):"]
        for rid in q["exact_rows"]:
            ej = q["exact_judgements"][rid]
            adj.append(f"  - {row_text(rid)} [A: {cell(label_text(ej['a']))}] "
                       f"[B: {cell(label_text(ej['b']))}] [tool: {rows[rid]['tool_row_class']}]")
        adj.append("")
    other_refusals = [q for q in c_refusals if q not in c_lost and q["kind"] == "answerable"]
    adj += [f"## 3. Policy C's other refusals on answerable queries: no usable row under any source ({len(other_refusals)} queries)",
            "", "Given so that the \"justified\" verdicts can be checked too.", ""]
    for q in other_refusals:
        line = q["policy"]["C"]["line"]
        adj += [f"### {q['query_id']}  (EC {q['ec']} {cell(q['enzyme_name'])}, {QUANTITY_TITLE[q['quantity']]})",
                "",
                f"- Query: organism **{cell(q['organism'])}**, compound **{cell(q['compound'])}**.",
                f"- C's source: `{line['c_source']}`; stated reason: {cell(line['c_refusal_reason'])}",
                f"- Exactly-matching rows ({len(q['exact_rows'])}):"]
        for rid in q["exact_rows"]:
            ej = q["exact_judgements"][rid]
            adj.append(f"  - {row_text(rid)} [A: {cell(label_text(ej['a']))}] "
                       f"[B: {cell(label_text(ej['b']))}] [tool: {rows[rid]['tool_row_class']}]")
        adj.append("")
    adj += [f"## 4. Tasks on which annotators A and B differ ({len(disagreements)})", ""]
    for d in disagreements:
        adj += [f"- `{d['id']}` query `{d['query_id']}`: {row_text(d['row_id'])} "
                f"[A: {cell(label_text(ann['A'][d['id']]))}] [B: {cell(label_text(ann['B'][d['id']]))}]"]
    adj.append("")
    with open(os.path.join(RESULTS, "heldout_for_adjudication.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(adj))

    # ---- JSON --------------------------------------------------------------
    def strip(obj):
        return obj

    summary = {
        "generated_by": "paper/heldout/score_heldout.py",
        "label_status": "annotator labels are provisional, AI-assigned and unadjudicated",
        "definitions": {
            "primary_error": sorted(PRIMARY), "primary_or_tagged": sorted(PROTOCOL),
            "sensitivity_error": sorted(SENSITIVITY),
            "bootstrap": {"unit": "enzyme (EC number)", "enzymes": len(enzymes),
                          "resamples": RESAMPLES, "seed": SEED, "interval": "percentile 2.5-97.5"},
        },
        "input_checks": input_checks,
        "annotation_validation": validation,
        "agreement": agreement,
        "annotator_disagreements": disagreements,
        "results": results,
        "c_refusals": {"total": len(c_refusals), "by_source_and_verdict": reasons,
                       "stated_reasons": [{"c_source": k[0], "kind": k[1], "reason": k[2], "queries": v}
                                          for k, v in sorted(reason_text.items())]},
        "c_answers_by_source": {" / ".join(k): v for k, v in c_answer_sources.items()},
        "unanswerable": unanswerable,
        "cluster_bootstrap": boot,
        "per_enzyme": {s: {e: {"enzyme_name": names[e],
                               **{p: per_enzyme[s][p][e] for p in POLICIES}} for e in enzymes}
                       for s in SOURCES},
        "adjudication": {"c_answers_not_plainly_usable_by_A_or_B": [q["query_id"] for q in c_flagged],
                         "c_answers_flag_counts": {f"{k[0]}: {k[1]}": v for k, v in sorted(kinds.items())},
                         "c_refusals_lost_or_undetermined_under_some_source": [q["query_id"] for q in c_lost]},
    }
    with open(os.path.join(RESULTS, "heldout_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1, ensure_ascii=False, sort_keys=False)
        fh.write("\n")

    # ---- Markdown ----------------------------------------------------------
    md = ["# Held-out benchmark: scores", "",
          "Generated by `paper/heldout/score_heldout.py` from `heldout_queries.csv`, `heldout_rows.csv` and",
          "the label files. The annotator labels (A, B) are **provisional, AI-assigned and unadjudicated**.",
          "The tool labels are Caterva's own classifiers and are circular for policy C. The four label",
          "sources are reported separately and never merged. Every proportion is k/n with a Wilson 95%",
          "interval; cluster-bootstrap intervals are in their own section.", "",
          "## Definitions", "",
          "- **Primary error**: wrong organism, wrong compound, variant, or altered preparation/assay.",
          "- **Tagged** and **isozyme-specific** rows are reported in their own lines and are not in the",
          "  primary error rate. Two sensitivity lines add them back: primary + tagged (PROTOCOL.md lists",
          "  \"tagged\" under protein variant), and primary + tagged + isozyme-specific.",
          "- Tool classes: variant = `tool_variant_mutant`; isozyme-specific = `tool_variant_isozyme`;",
          "  altered = `tool_altered_prep`; tagged = `tool_construct`, the nearest tool class (it also covers",
          "  isolated domains, fusions and added cosolvent). Tool flags are not exclusive.",
          "- **Usable row** (strict): labelled, every field definite, organism yes, compound same, status usable.",
          "  Lenient lines count tagged and isozyme-specific rows as usable.",
          "- **Unresolved**: a field marked \"unsure\", or (consensus) a field on which A and B differ.",
          "  **Unlabelled**: no valid label. Both stay in the denominators and have their own lines.",
          "- **Exactly-matching rows** of a query: parsed rows whose organism and compound cells equal the",
          "  query's (case-insensitive, whitespace-normalised). **Multi-row query**: more than one such row.",
          "- **Coverage**: queries answered with a usable row / queries with at least one usable",
          "  exactly-matching row. A refusal is **justified** if no exactly-matching row is usable, **lost",
          "  coverage** if one is, **undetermined** if none is usable but one is unresolved or unlabelled.",
          "", "## Inputs and validation", "",
          f"- Queries: {len(qlist)} ({len(subsets['answerable queries'])} answerable, {len(unans)} unanswerable); "
          f"policy lines: {len(q_lines)}; parsed rows: {len(rows)}; enzymes: {len(enzymes)}.",
          f"- Label tasks: {len(task_ids)} (index) / {len(tasks)} (batch files); ids unique: "
          f"{input_checks['index_ids_unique']}; index ids equal batch ids: {input_checks['index_ids_equal_batch_ids']}.",
          f"- Queries whose recomputed exactly-matching row count differs from the run's: {len(exact_mismatch)}"
          + (f" ({', '.join(exact_mismatch)})" if exact_mismatch else "") + ".",
          f"- Returned rows without a label task: {len(returned_without_task)}"
          + (f" ({'; '.join(returned_without_task)})" if returned_without_task else "") + ".",
          f"- Exactly-matching rows without a label task: {len(exact_without_task)}"
          + (f" ({'; '.join(exact_without_task)})" if exact_without_task else "") + ".",
          f"- Exactly-matching rows per query (rows: queries): "
          + ", ".join(f"{k}: {v}" for k, v in input_checks["exact_row_count_distribution"].items()) + ".",
          f"- Multi-row queries: {input_checks['multi_row_queries']}.", "",
          "| annotator | files | label lines | valid labels | missing ids | duplicated ids | unknown ids | malformed lines | unlabelled tasks |",
          "|---|---|---|---|---|---|---|---|---|"]
    for name in ("A", "B"):
        v = validation[name]
        md.append(f"| {name} | {v['files']} | {v['label_lines']} | {v['valid_labels']} | {len(v['missing_ids'])} | "
                  f"{len(v['duplicated_ids'])} | {len(v['unknown_ids'])} | {len(v['malformed'])} | {len(v['unlabelled_tasks'])} |")
    md.append("")
    for name in ("A", "B"):
        v = validation[name]
        for key in ("missing_ids", "duplicated_ids", "unknown_ids"):
            if v[key]:
                md.append(f"- Annotator {name} {key.replace('_', ' ')}: {', '.join(v[key])}")
        for p in v["malformed"]:
            md.append(f"- Annotator {name} malformed: {p['file']} line {p['line']} id {p['id']}: {p['problem']}")
    md += ["", "Label values (valid labels only):", "",
           "| field | value | A | B |", "|---|---|---|---|"]
    for f in FIELDS:
        for value in VOCAB[f]:
            md.append(f"| {f} | {value} | {validation['A']['value_counts'][f].get(value, 0)} | "
                      f"{validation['B']['value_counts'][f].get(value, 0)} |")
    md += ["", f"Non-empty notes: A {validation['A']['notes_non_empty']}, B {validation['B']['notes_non_empty']}.", ""]

    md += ["## Inter-annotator agreement and agreement with the tool labels", "",
           "Over the tasks both sides labelled. \"unsure\" is a category of its own. For the tool, organism_match",
           "and compound_match are its wrong-organism / wrong-compound flags (not set for an exactly-matching row",
           "no policy returned), and row_status is its row class mapped as above (classes \"predicted\" and",
           "\"flagged\" have no annotator counterpart and count as disagreement).", "",
           "| pair | tasks | field | raw agreement k/n (Wilson 95%) | Cohen's kappa |", "|---|---|---|---|---|"]
    for pair, block in agreement.items():
        for f in FIELDS:
            k = block[f]
            md.append(f"| {pair} | {block['tasks_labelled_by_both']} | {f} | "
                      f"{show({'k': k['agree'], 'n': k['n'], 'wilson95': k.get('raw_agreement_wilson95')})} | "
                      f"{'undefined' if k['kappa'] is None else format(k['kappa'], '.3f')} |")
        md.append(f"| {pair} | {block['tasks_labelled_by_both']} | all three fields | "
                  f"{show(block['all_three_fields_equal'])} | |")
    md += ["", "row_status cross-tabulations (left label / right label: tasks):", ""]
    for pair in ("A vs B", "A vs tool", "B vs tool"):
        conf = agreement[pair]["row_status"]["confusion"]
        md.append(f"- {pair}: " + "; ".join(f"{k}: {v}" for k, v in conf.items()))
    md += ["", f"Tasks on which A and B differ in at least one field: {len(disagreements)} "
               "(listed in `heldout_for_adjudication.md`, section 4).", ""]

    for s in SOURCES:
        md += [f"## Label source: {SOURCE_TITLE[s]}", ""]
        for scope in ("all queries", "answerable queries", "multi-row queries"):
            qs = subsets[scope]
            ex = collections.Counter(q["exists_strict"][s] for q in qs)
            md += [f"### {scope}", "",
                   f"Queries: {len(qs)}; with a usable exactly-matching row: {ex['yes']}; with none: {ex['no']}; "
                   f"undetermined: {ex['undetermined']}.", ""]
            md += measure_table(results[s][scope], s) + [""]
        md += ["### Split by quantity and query type", "",
               "| subset | queries | usable row exists / none / undetermined | policy | answered | primary error, of answered | "
               "primary + tagged + isozyme, of answered | unresolved, of answered | unlabelled, of answered | coverage | "
               "lost coverage | no usable row: answered anyway |",
               "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for scope, qs in subsets.items():
            ex = collections.Counter(q["exists_strict"][s] for q in qs)
            for p in POLICIES:
                m = results[s][scope][p]
                md.append(f"| {scope} | {len(qs)} | {ex['yes']} / {ex['no']} / {ex['undetermined']} | {p} | "
                          f"{show(m['answered'])} | {show(m['of_answered']['primary_error'])} | "
                          f"{show(m['of_answered']['sensitivity_error'])} | {show(m['of_answered']['unresolved'])} | "
                          f"{show(m['of_answered']['unlabelled'])} | {show(m['strict']['coverage'])} | "
                          f"{show(m['strict']['lost_coverage'])} | {show(m['strict']['no_usable_row_answered'])} |")
        md.append("")
        md += ["### Error classes by quantity (of answered; all queries of the quantity)", "",
               "| quantity | policy | answered | wrong organism | wrong compound | variant | altered | tagged | isozyme-specific |",
               "|---|---|---|---|---|---|---|---|---|"]
        for qn, title in QUANTITY_TITLE.items():
            for p in POLICIES:
                m = results[s][f"{title}, all queries"][p]
                oa = m["of_answered"]
                md.append(f"| {title} | {p} | {m['answered']['k']} | " + " | ".join(
                    show(oa[c]) for c in ("wrong_organism", "wrong_compound", "variant", "altered",
                                          "tagged", "isozyme")) + " |")
        md.append("")
        md += ["### Policy C's refusals and its stated reasons", "",
               "| C's `source` | query kind | verdict under this label source | queries |", "|---|---|---|---|"]
        for r in reasons[s]:
            md.append(f"| {r['c_source']} | {r['kind']} | {r['verdict']} | {r['queries']} |")
        m = results[s]["all queries"]["C"]["strict"]
        md += ["", f"Total refusals: {m['refusals']}; justified {show(m['refusals_justified'])}; "
                   f"lost coverage {show(m['refusals_lost_coverage'])}; undetermined {show(m['refusals_undetermined'])}.",
               ""]

    md += ["## Policy C's stated refusal reasons (label-independent)", "",
           "Cross-species reasons differ only in the organisms named and are pooled.", "",
           "| C's `source` | query kind | stated reason | queries |", "|---|---|---|---|"]
    for (src, kind, text), v in sorted(reason_text.items()):
        md.append(f"| {src} | {kind} | {cell(text)} | {v} |")
    md += ["", "Policy C's answers by source (kind / source / row match / cross-species flag: queries): "
           + "; ".join(f"{' / '.join(k)}: {v}" for k, v in c_answer_sources.items()) + ".", ""]

    md += ["## Unanswerable queries", "",
           f"{len(unans)} queries: an organism with no row of that quantity on the page. The correct behaviour is to return no value.",
           "", "| policy | returned a value anyway | refused | Km | kcat | Ki |", "|---|---|---|---|---|---|"]
    for p in POLICIES:
        b = unanswerable["by_policy"][p]
        md.append(f"| {p} | {show(b['returned_a_value'])} | {show(b['refused'])} | " + " | ".join(
            show(unanswerable["by_policy_and_quantity"][f"{p} {t}"]) for t in QUANTITY_TITLE.values()) + " |")
    md += ["", "(Km / kcat / Ki columns: returned a value anyway.)", "",
           "Labels of the rows returned on unanswerable queries:", "",
           "| policy | label source | rows returned | wrong organism | organism labelled as matching | organism unresolved | unlabelled | usable (strict) |",
           "|---|---|---|---|---|---|---|---|"]
    for p in POLICIES:
        b = unanswerable["by_policy"][p]
        for s in SOURCES:
            x = b["labels_of_returned_rows"][s]
            md.append(f"| {p} | {s} | {b['returned_a_value']['k']} | {x['wrong_organism']} | {x['organism_match_yes']} | "
                      f"{x['organism_unresolved']} | {x['unlabelled']} | {x['usable_strict']} |")
    md += ["", "Policy C's `source` on unanswerable queries: "
           + "; ".join(f"{k}: {v}" for k, v in unanswerable["c_sources"].items()) + ".", ""]

    md += ["## Cluster (enzyme-level) bootstrap", "",
           f"{len(enzymes)} enzymes resampled with replacement, {RESAMPLES} resamples, seed {SEED}; percentile 95% interval.",
           "Each cell: k/n = rate (bootstrap 95%). \"[N resamples]\" marks a rate whose denominator was zero in some resamples.",
           ""]
    for scope in ("all queries", "multi-row queries", "unanswerable queries"):
        md += [f"### {scope}", "", "| label source | rate | B1 | B2 | C |", "|---|---|---|---|---|"]
        for s in SOURCES:
            for title in boot[s][scope]["C"]:
                md.append(f"| {s} | {title} | " + " | ".join(
                    show_boot(boot[s][scope][p][title]) for p in POLICIES) + " |")
        md.append("")
    md += ["Wilson and bootstrap intervals side by side, all queries:", "",
           "| label source | policy | rate | k/n | Wilson 95% | cluster bootstrap 95% | enzymes contributing to numerator / denominator |",
           "|---|---|---|---|---|---|---|"]
    for s in SOURCES:
        for p in POLICIES:
            for title, get in HEADLINES[1:5]:
                b = boot[s]["all queries"][p][title]
                w = wilson(b["k"], b["n"])
                md.append(f"| {s} | {p} | {title} | {b['k']}/{b['n']} | "
                          + ("-" if w is None else f"{100 * w[0]:.1f}-{100 * w[1]:.1f}") + " | "
                          + ("-" if not b.get("bootstrap95") else
                             f"{100 * b['bootstrap95'][0]:.1f}-{100 * b['bootstrap95'][1]:.1f}") + " | "
                          f"{b['enzymes_with_numerator']} / {b['enzymes_with_denominator']} |")
    md.append("")

    md += ["## Per-enzyme counts", "",
           "Per policy: answered / primary errors / primary + tagged + isozyme-specific errors / unresolved. "
           "C also: refused / lost coverage. \"usable\" = queries with a usable exactly-matching row "
           "(u = undetermined).", ""]
    for s in SOURCES:
        md += [f"### {s}", "",
               "| EC | enzyme | queries | usable | B1 ans/prim/sens/unres | B2 ans/prim/sens/unres | C ans/prim/sens/unres | C refused | C lost coverage | C covered |",
               "|---|---|---|---|---|---|---|---|---|---|"]
        tot = collections.Counter()
        for e in enzymes:
            cells_ = []
            for p in POLICIES:
                m = per_enzyme[s][p][e]
                oa = m["of_answered"]
                cells_.append(f"{m['answered']['k']}/{oa['primary_error']['k']}/{oa['sensitivity_error']['k']}/{oa['unresolved']['k']}")
            m = per_enzyme[s]["C"][e]
            und = m["strict"]["queries_undetermined"]
            md.append(f"| {e} | {cell(names[e])} | {m['queries']} | {m['strict']['queries_with_usable_row']}"
                      + (f" (u {und})" if und else "") + " | " + " | ".join(cells_)
                      + f" | {m['refused']['k']} | {m['strict']['lost_coverage']['k']} | {m['strict']['coverage']['k']} |")
        md.append("")
        dist = {}
        for p in POLICIES:
            dist[p] = sum(1 for e in enzymes if per_enzyme[s][p][e]["of_answered"]["primary_error"]["k"] > 0)
        md += [f"Enzymes with at least one primary error: B1 {dist['B1']}, B2 {dist['B2']}, C {dist['C']} of {len(enzymes)}.", ""]

    md += ["## Items for adjudication", "",
           f"- Policy C answers that A or B did not label plainly usable: {len(c_flagged)} queries "
           "(by annotator and label: " + "; ".join(f"{k[0]} {k[1]}: {v}" for k, v in sorted(kinds.items())) + ").",
           f"- Policy C refusals that are lost coverage or undetermined under at least one label source: {len(c_lost)} queries.",
           f"- Tasks on which A and B differ: {len(disagreements)}.",
           "- All are listed with the row text in `paper/results/heldout_for_adjudication.md`.", ""]
    with open(os.path.join(RESULTS, "heldout_summary.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md))

    print(f"queries {len(qlist)}; tasks {len(task_ids)}; "
          f"A valid {validation['A']['valid_labels']}; B valid {validation['B']['valid_labels']}; "
          f"C answers for adjudication {len(c_flagged)}; C refusals for adjudication {len(c_lost)}; "
          f"A/B disagreements {len(disagreements)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
