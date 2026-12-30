#!/usr/bin/env python3
"""Lay out one isolated directory per annotator and batch, and collect the labels back.

    python paper/heldout3/make_label_dirs.py lay   --work DIR
    python paper/heldout3/make_label_dirs.py gather --work DIR

`lay` writes DIR/<A|B>/batch_NN/{GUIDE.md,tasks.tsv}: the labelling guide and that
batch's task lines, and nothing else. An annotator is given only its own directory,
so it cannot see which policy returned a row, the other annotator's labels, or any
other file of the repository. `gather` copies each DIR/<A|B>/batch_NN/labels.tsv
into paper/heldout3/labels/annotator_<A|B>/batch_NN.tsv after checking that the ids
are exactly the batch's, in order, and that every value is one the guide allows;
a file that fails a check is reported and not copied, so the run can be repeated
for that batch alone.

The second benchmark laid its directories out by hand. This script does the same
thing so a collaborator can repeat the labelling without guessing at the layout.
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WHO = ("A", "B")
ORGANISM = ("yes", "no", "unsure")
COMPOUND = ("same", "different", "unsure")
STATUS = ("usable", "variant", "allele", "tagged", "isozyme", "altered", "computed", "unsure")
FIELDS = ("id", "organism_match", "compound_match", "row_status", "note")


def batches() -> list[Path]:
    found = sorted((HERE / "labels" / "tasks").glob("batch_*.tsv"))
    if not found:
        sys.exit("no batch files: run `benchmark.py run` first")
    return found


def lay(work: Path) -> int:
    for who in WHO:
        for batch in batches():
            room = work / who / batch.stem
            room.mkdir(parents=True, exist_ok=True)
            shutil.copy(HERE / "labels" / "GUIDE.md", room / "GUIDE.md")
            shutil.copy(batch, room / "tasks.tsv")
            print(room)
    print(f"laid out {len(WHO) * len(batches())} directories under {work}")
    return 0


def check(batch: Path, labels: Path) -> list[str]:
    want = [t["id"] for t in csv.DictReader(batch.open(encoding="utf-8"), delimiter="\t")]
    with labels.open(encoding="utf-8", newline="") as fh:
        got = list(csv.DictReader(fh, delimiter="\t"))
    wrong = []
    if [g.get("id") for g in got] != want:
        wrong.append(f"ids differ: {len(got)} lines for {len(want)} tasks")
        return wrong
    for g in got:
        if g.get("organism_match") not in ORGANISM:
            wrong.append(f"{g['id']}: organism_match {g.get('organism_match')!r}")
        if g.get("compound_match") not in COMPOUND:
            wrong.append(f"{g['id']}: compound_match {g.get('compound_match')!r}")
        if g.get("row_status") not in STATUS:
            wrong.append(f"{g['id']}: row_status {g.get('row_status')!r}")
        if any(c in (g.get("note") or "") for c in "\t\""):
            wrong.append(f"{g['id']}: note holds a tab or a quote")
    return wrong


def gather(work: Path) -> int:
    trouble = {}
    for who in WHO:
        out = HERE / "labels" / f"annotator_{who}"
        out.mkdir(parents=True, exist_ok=True)
        for batch in batches():
            labels = work / who / batch.stem / "labels.tsv"
            if not labels.exists():
                trouble[f"{who}/{batch.stem}"] = ["no labels.tsv"]
                continue
            wrong = check(batch, labels)
            if wrong:
                trouble[f"{who}/{batch.stem}"] = wrong[:5]
                continue
            shutil.copy(labels, out / f"{batch.stem}.tsv")
            print(f"{who} {batch.stem}: ok")
    if trouble:
        print(json.dumps(trouble, indent=1))
        print(f"{len(trouble)} batch(es) not collected; label those again")
        return 1
    print("every batch collected")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("lay", "gather"))
    ap.add_argument("--work", type=Path, required=True)
    args = ap.parse_args()
    return lay(args.work) if args.step == "lay" else gather(args.work)


if __name__ == "__main__":
    raise SystemExit(main())
