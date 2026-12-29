#!/usr/bin/env python3
"""The expert-adjudication packet: what a biochemist has to read, and nothing else.

    .venv/bin/python paper/adjudication/build_packet.py

WHY THIS EXISTS

Every rate in the paper is a rate of COMMENTARY-LABELLED attribution error. An
AI annotator read each BRENDA row's commentary and judged whether it describes
the natural, untagged enzyme in an ordinary assay. No biochemist has checked a
label against the paper the row came from. Until one has, the paper cannot say
how often a lookup returns a biologically wrong constant.

Two earlier files (`paper/heldout/score_heldout.py` and
`paper/heldout3/for_adjudication.py`) already list the rows that decide a score
in samples 1 and 3. This packet adds the three things they do not have, and
covers all three samples in one place:

  1. THE PAPER. A row's `reference` cell holds BRENDA's internal reference id,
     which names nothing. `references.py` reads the page's own References
     table and turns that id into authors, title, journal, year and, for about
     nine in ten, a PubMed link. Adjudication means reading the paper, so
     without this the packet was asking for work it did not make possible.

  2. ROWS LABELLED USABLE. Checking only the rows an arm got wrong measures the
     annotator's false positives and nothing else. The error that actually
     harms a user is the undeclared one: a row whose commentary says nothing
     and whose paper says "H48A". No sample had ever drawn those rows for
     checking, so the paper's undeclared-error rate is unmeasured and says so.
     Tier 2 below draws a stratified sample of them, oversampling empty
     commentary, where such a row must hide.

  3. AN AUDIT OF ANNOTATOR A. After the second sample was scored, a review of
     the twenty rows the two annotators disagreed on found nine labels of
     annotator B that contradicted the row's own words. Annotator A carries
     every primary result and was checked on exactly those nine rows. Tier 3
     draws a plain random sample of A's labels so that A can be audited the
     way B was.

WHAT THE PACKET IS

For each sample, a blinded worksheet (`worksheet.tsv`, and `rows.md` to read)
holding the row, the query, the commentary and the citation -- and no label, no
arm, no tier, in an order fixed by a seed. The adjudicator fills in four
columns. `key.tsv`, written beside it, holds what was hidden; it is for after.
`score_adjudicated.py` reads a filled worksheet back and recomputes.

Reads committed files only. Fetches nothing. Writes only under `packet/`.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from references import BRENDA_URL, citation, read_page_references   # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
PAPER = HERE.parent

#: Each sample: where its labels live, where its answers live, its seed.
#: The first sample keeps its answers in `paper/results/`, the later two beside
#: their own labels; everything else about the layout is the same.
SAMPLES = {
    "sample1": {"dir": PAPER / "heldout", "answers": PAPER / "results" / "heldout_queries.csv",
                "seed": 20261224, "enzymes": 39, "label_prefix": "L"},
    "sample2": {"dir": PAPER / "heldout2", "answers": PAPER / "heldout2" / "queries.csv",
                "seed": 20261226, "enzymes": 80, "label_prefix": "M"},
    "sample3": {"dir": PAPER / "heldout3", "answers": PAPER / "heldout3" / "queries.csv",
                "seed": 20261227, "enzymes": 80, "label_prefix": "M"},
}

#: The three reasons a row is in the packet. A row gets the first that applies,
#: so the tiers are disjoint and the counts add up.
TIERS = ("decides a score", "labelled usable", "annotator A audit")

#: Row statuses that `is_error` counts as wrong (benchmark.py's WRONG_STATUSES).
WRONG = ("variant", "allele", "tagged", "altered")

#: The columns the adjudicator fills in.
ANSWER_COLUMNS = ("organism_match", "compound_match", "row_status", "note")

#: How many rows to draw for tiers 2 and 3, per sample. Tier 2's size is the
#: one that matters: with 100 rows checked and no undeclared error found, the
#: 95% upper bound on the undeclared rate is about 3%, which is the same size
#: as the differences the paper reports and so the smallest sample that can
#: say anything about them. Lower it with --usable/--audit to get a packet a
#: person will actually finish; the bound widens accordingly and
#: score_adjudicated.py prints the bound it earns rather than assuming one.
USABLE_DEFAULT = 100
AUDIT_DEFAULT = 50

#: Tier 2 strata, in the order they are filled. An empty commentary is where an
#: undeclared variant has to hide -- the annotator had nothing to read -- so
#: those rows are taken at twice their share of the labelled rows.
EMPTY_OVERSAMPLE = 2.0


def read_tsv(path: pathlib.Path) -> list:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def read_csv(path: pathlib.Path) -> list:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def order(seed, salt: str, key: str) -> str:
    """A deterministic shuffle key. The same device the benchmarks use: a hash
    of the seed and the id, so a draw is reproducible without numpy and cannot
    drift with a library version."""
    return hashlib.sha256(f"{seed}|{salt}|{key}".encode()).hexdigest()


def load_sample(name: str) -> dict:
    """Everything the packet needs about one sample, from its committed files."""
    spec = SAMPLES[name]
    root = spec["dir"]
    labels_dir = root / "labels"
    index = {r["id"]: r for r in read_tsv(labels_dir / "task_index.tsv")}
    tasks = {}
    for batch in sorted((labels_dir / "tasks").glob("*.tsv")):
        for row in read_tsv(batch):
            tasks[row["id"]] = row
    labels: dict = {}
    for who in "AB":
        # The second sample names these part_*.tsv and the others batch_*.tsv.
        # Globbing only one pattern silently gave that sample zero labels and
        # so an empty packet, which is why both are matched here.
        files = sorted((labels_dir / f"annotator_{who}").glob("*.tsv"))
        assert files, f"{name}: no label files for annotator {who}"
        for batch in files:
            for row in read_tsv(batch):
                labels.setdefault(row["id"], {})[who] = row
    answers = read_csv(spec["answers"])
    return {"name": name, "root": root, "spec": spec, "index": index,
            "tasks": tasks, "labels": labels, "answers": answers}


def arms_and_withheld(sample: dict) -> tuple:
    """Which arms returned each row, and which rows an ADR 0184 refusal withheld.

    Built by (query_id, row_id), which is the only key the answer files and the
    task index share.
    """
    by_key = {}
    for task_id, idx in sample["index"].items():
        by_key.setdefault((idx["query_id"], idx["row_id"]), []).append(task_id)
    by_query = {}
    for task_id, idx in sample["index"].items():
        by_query.setdefault(idx["query_id"], []).append(task_id)

    arms: dict = {}
    withheld: dict = {}
    for a in sample["answers"]:
        policy = a.get("policy", "")
        if a.get("status") == "answered" and a.get("row_id"):
            for task_id in by_key.get((a.get("query_id", ""), a["row_id"]), ()):
                arms.setdefault(task_id, set()).add(policy)
        if policy == "C" and a.get("status") == "refused" \
                and a.get("c_source") == "altered_withheld":
            for task_id in by_query.get(a.get("query_id", ""), ()):
                withheld.setdefault(task_id, set()).add(a["query_id"])
    return arms, withheld


def disagreements(sample: dict) -> set:
    """Rows the two annotators read differently, by any of the three fields."""
    return {i for i, pair in sample["labels"].items()
            if "A" in pair and "B" in pair
            and any(pair["A"][f] != pair["B"][f]
                    for f in ("organism_match", "compound_match", "row_status"))}


def classify(sample: dict, arms: dict, withheld: dict, n_usable: int, n_audit: int) -> dict:
    """task_id -> tier, for the rows the packet shows.

    Tier 1 is every row whose label moves either measure, by the same test
    `for_adjudication.py` uses: a status other than usable, a mismatched
    organism or compound, a disagreement between the annotators, or a row a
    refusal withheld. Tiers 2 and 3 are drawn from what is left.
    """
    labels = sample["labels"]
    seed = sample["spec"]["seed"]

    def label_of(task_id, who):
        return labels[task_id].get(who) or labels[task_id].get("A")

    decisive = set()
    for task_id in labels:
        for who in "AB":
            lab = label_of(task_id, who)
            if lab is None:
                continue
            if lab["row_status"] != "usable" or lab["organism_match"] != "yes" \
                    or lab["compound_match"] != "same":
                decisive.add(task_id)
                break
    disagreed = disagreements(sample)
    # A row no arm returned cannot decide a score. The first sample labelled
    # every matching row of every query, so without this the tier held 574 of
    # its 1044 rows instead of 303; in the later samples, which labelled only
    # the rows an arm could return, it changes nothing (sample 3 gives 149
    # either way, the number its own for_adjudication.py prints).
    decisive = (decisive & set(arms)) | disagreed | set(withheld)

    tier = {i: TIERS[0] for i in decisive}

    # Tier 2: rows every annotator called plainly usable. Those are the rows
    # the paper's own error rate treats as right, and no one has checked one.
    plain = [i for i in labels if i not in tier and all(
        (label_of(i, w) or {}).get("row_status") == "usable"
        and (label_of(i, w) or {}).get("organism_match") == "yes"
        and (label_of(i, w) or {}).get("compound_match") == "same"
        for w in ("A", "B") if w in labels[i])]
    empty = [i for i in plain if not (sample["tasks"].get(i, {}).get("row_commentary") or "").strip()]
    spoken = [i for i in plain if i not in set(empty)]
    share = (len(empty) / len(plain)) if plain else 0.0
    want_empty = min(len(empty), round(n_usable * min(1.0, share * EMPTY_OVERSAMPLE)))
    want_spoken = min(len(spoken), n_usable - want_empty)
    for pool, want, salt in ((empty, want_empty, "usable-empty"),
                             (spoken, want_spoken, "usable-spoken")):
        for task_id in sorted(pool, key=lambda i: order(seed, salt, i))[:want]:
            tier[task_id] = TIERS[1]

    # Tier 3: a plain random sample of what is still left, so that annotator A
    # is audited on rows chosen by nothing but the seed.
    rest = [i for i in labels if i not in tier]
    for task_id in sorted(rest, key=lambda i: order(seed, "audit", i))[:min(len(rest), n_audit)]:
        tier[task_id] = TIERS[2]
    return tier


def page_references(sample: dict, ecs: set) -> dict:
    """ec -> {reference id: entry}, read from the stored pages."""
    out = {}
    for ec in sorted(ecs):
        page = sample["root"] / "pages" / f"brenda_{ec}.html.gz"
        out[ec] = read_page_references(page) if page.exists() else {}
    return out


def row_reference_id(sample: dict, task_id: str, pages: dict) -> str:
    """The row's BRENDA reference cell, by whichever route this sample allows.

    Two routes, because the samples number their rows differently and only one
    of them records the reference in its answer file:

      p<N>  the later samples: N is `page_reader`'s page-row index, so the
            reference is read straight from the stored page. Exact, and it
            works for a row no arm returned.
      r<N>  the first sample: N is the resolver parser's own index, which is
            not the page's, so the page cannot be indexed by it -- but that
            sample's answer file carries a `row_reference` column, which the
            later ones do not.

    Returns "" when neither route has it, which is then reported rather than
    filled in with a guess.
    """
    idx = sample["index"][task_id]
    row_id = idx["row_id"]
    task = sample["tasks"].get(task_id, {})
    tail = row_id.rsplit(":", 1)[-1]
    if tail.startswith("p") and tail[1:].isdigit():
        rows = pages.get((task.get("ec", ""), task.get("quantity", "").lower()), [])
        n = int(tail[1:])
        if n < len(rows):
            return (rows[n].get("reference") or "").strip()
        return ""
    for a in sample["answers"]:
        if a.get("row_id") == row_id and a.get("query_id") == idx["query_id"]:
            ref = (a.get("row_reference") or "").strip()
            if ref:
                return ref
    return ""


def page_rows(sample: dict, wanted: set) -> dict:
    """(ec, quantity) -> the stored page's rows for that table."""
    import gzip
    sys.path.insert(0, str(PAPER / "heldout"))
    import page_reader                                  # noqa: PLC0415
    out: dict = {}
    for ec in sorted({e for e, _ in wanted}):
        page = sample["root"] / "pages" / f"brenda_{ec}.html.gz"
        if not page.exists():
            continue
        with gzip.open(page, "rt", errors="replace") as fh:
            tables = page_reader.read_tables(fh.read())
        for quantity, table in tables.items():
            out[(ec, quantity)] = table["rows"]
    return out


def build(name: str, n_usable: int, n_audit: int, out_root: pathlib.Path) -> dict:
    sample = load_sample(name)
    arms, withheld = arms_and_withheld(sample)
    tier = classify(sample, arms, withheld, n_usable, n_audit)
    ecs = {sample["tasks"][i]["ec"] for i in tier if i in sample["tasks"]}
    refs = page_references(sample, ecs)
    pages = page_rows(sample, {(sample["tasks"][i]["ec"],
                                sample["tasks"][i].get("quantity", "").lower())
                               for i in tier if i in sample["tasks"]})
    seed = sample["spec"]["seed"]

    # One order for the whole worksheet, so that the tiers are not readable
    # from the order and the adjudicator cannot tell a decisive row from a
    # control. This is the blinding.
    # The rows the REGISTERED primary outcome rests on -- the queries the ADR
    # 0184 refusal withheld, and the rows the two annotators read differently
    # -- are few, and a seeded draw could put them anywhere. They go first so
    # that stopping part-way cannot lose them. Everything after is in blinded
    # order, so any prefix of it is still an unbiased subsample. Knowing that a
    # row matters is not knowing how to judge it, which is the only thing the
    # blinding has to protect.
    first = sorted(set(withheld) | disagreements(sample),
                   key=lambda i: order(seed, "worksheet", i))
    shown = first + sorted(set(tier) - set(first),
                           key=lambda i: order(seed, "worksheet", i))

    rows, keys = [], []
    no_citation = 0
    for task_id in shown:
        task = sample["tasks"].get(task_id, {})
        idx = sample["index"][task_id]
        ref_id = row_reference_id(sample, task_id, pages)
        entry = refs.get(task["ec"], {}).get(ref_id, {})
        cite = citation(entry)
        if not cite:
            no_citation += 1
        rows.append({
            "id": task_id,
            "quantity": task.get("quantity", ""),
            "ec": task.get("ec", ""),
            "enzyme": task.get("enzyme_name", ""),
            "asked_organism": task.get("query_organism", ""),
            "asked_compound": task.get("query_compound", ""),
            "row_organism": task.get("row_organism", ""),
            "row_compound": task.get("row_compound", ""),
            "row_value": task.get("row_value", ""),
            "row_commentary": task.get("row_commentary", ""),
            "citation": cite,
            "pubmed_url": entry.get("pubmed_url", ""),
            "brenda_page": BRENDA_URL.format(task.get("ec", "")),
            "organism_match": "", "compound_match": "", "row_status": "", "note": "",
        })
        pair = sample["labels"][task_id]
        keys.append({
            "id": task_id, "tier": tier[task_id],
            "query_id": idx["query_id"], "row_id": idx["row_id"],
            "returned_by": " ".join(sorted(arms.get(task_id, ()))),
            "withheld_by_refusal": "yes" if task_id in withheld else "",
            "A_organism": pair.get("A", {}).get("organism_match", ""),
            "A_compound": pair.get("A", {}).get("compound_match", ""),
            "A_status": pair.get("A", {}).get("row_status", ""),
            "A_note": pair.get("A", {}).get("note", ""),
            "B_organism": pair.get("B", {}).get("organism_match", ""),
            "B_compound": pair.get("B", {}).get("compound_match", ""),
            "B_status": pair.get("B", {}).get("row_status", ""),
            "B_note": pair.get("B", {}).get("note", ""),
            "reference_id": ref_id,
        })

    out = out_root / name
    out.mkdir(parents=True, exist_ok=True)
    write_tsv(out / "worksheet.tsv", rows)
    write_tsv(out / "key.tsv", keys)
    (out / "rows.md").write_text(readable(name, sample, rows), encoding="utf-8")

    counts = {t: sum(1 for v in tier.values() if v == t) for t in TIERS}
    return {"sample": name, "rows": len(shown), "tiers": counts,
            "labelled_rows": len(sample["labels"]),
            "rows_without_a_citation": no_citation,
            "pages_without_a_references_table":
                sorted(ec for ec, r in refs.items() if not r)}


def write_tsv(path: pathlib.Path, rows: list) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]), delimiter="\t",
                                lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: " ".join(str(v).split()) for k, v in row.items()})


def readable(name: str, sample: dict, rows: list) -> str:
    """The same rows, to read rather than to fill in."""
    out = [f"# {name}: rows to adjudicate", "",
           f"{len(rows)} rows from the {sample['spec']['enzymes']} enzymes of this sample, in an",
           f"order fixed by seed {sample['spec']['seed']}. No label, no arm and no reason for a",
           "row's being here is shown: that is deliberate, and `key.tsv` beside this file holds",
           "all three for afterwards. Fill in `worksheet.tsv`, not this file.", "",
           "Read `../README.md` first.", ""]
    for n, r in enumerate(rows, 1):
        out += [f"## {n}. `{r['id']}`", "",
                f"- **asked**: {r['quantity']} of {r['enzyme']} (EC {r['ec']}) "
                f"in *{r['asked_organism']}* for {r['asked_compound']}",
                f"- **the row says**: *{r['row_organism']}*, {r['row_compound']}, {r['row_value']}",
                f"- **BRENDA's commentary**: {r['row_commentary'] or '(none)'}"]
        if r["citation"]:
            out.append(f"- **the paper**: {r['citation']}")
        else:
            out.append("- **the paper**: not in the stored page "
                       "(BRENDA served no References table for this enzyme)")
        if r["pubmed_url"]:
            out.append(f"- {r['pubmed_url']}")
        out += [f"- the enzyme on BRENDA: {r['brenda_page']}", ""]
    return "\n".join(out) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--samples", nargs="*", default=sorted(SAMPLES), choices=sorted(SAMPLES))
    ap.add_argument("--usable", type=int, default=USABLE_DEFAULT,
                    help=f"tier 2 rows per sample (default {USABLE_DEFAULT})")
    ap.add_argument("--audit", type=int, default=AUDIT_DEFAULT,
                    help=f"tier 3 rows per sample (default {AUDIT_DEFAULT})")
    ap.add_argument("--out", default=str(HERE / "packet"))
    args = ap.parse_args()

    out_root = pathlib.Path(args.out)
    report = {"usable_per_sample": args.usable, "audit_per_sample": args.audit, "samples": []}
    for name in args.samples:
        got = build(name, args.usable, args.audit, out_root)
        report["samples"].append(got)
        print(f"{name}: {got['rows']} rows "
              f"({', '.join(f'{v} {k}' for k, v in got['tiers'].items())}); "
              f"{got['rows_without_a_citation']} without a citation")
    report["total_rows"] = sum(s["rows"] for s in report["samples"])
    (out_root / "packet.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"\n{report['total_rows']} rows in all, under {out_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
