#!/usr/bin/env python3
"""The third sample's rows that decide a score, for a human biochemist.

    .venv/bin/python paper/heldout3/for_adjudication.py

Writes `paper/heldout3/for_adjudication.md`: every row whose label decides
whether an arm was wrong, plus every row ADR 0184's refusal withheld, plus
every row the two AI annotators labelled differently. The scores of
`summary.md` rest on these rows and on no others, so a biochemist who checks
them has checked the result.

The first section shows the rows with NO label and NO policy, in a shuffled
order fixed by the protocol's seed, so that reading it cannot be anchored by
what the annotators said. The sections after it show the labels.

It reads only files this benchmark committed and writes one file. It does not
score anything: `benchmark.py score` does that, from the labels, and would
have to be re-run after a human's labels are collected.
"""
from __future__ import annotations

import csv
import hashlib
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
STATUSES = ("usable", "variant", "allele", "tagged", "isozyme", "altered", "computed", "unsure")
WRONG = ("variant", "allele", "tagged", "altered")
ARMS = ("B2", "B3", "B5", "C", "C+", "C++")


def read_tsv(path: pathlib.Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def main() -> int:
    meta = json.loads((HERE / "run_meta.json").read_text(encoding="utf-8"))
    summary = json.loads((HERE / "summary.json").read_text(encoding="utf-8"))
    index = {r["id"]: r for r in read_tsv(HERE / "labels" / "task_index.tsv")}
    tasks = {}
    for batch in sorted((HERE / "labels" / "tasks").glob("batch_*.tsv")):
        for row in read_tsv(batch):
            tasks[row["id"]] = row
    labels = {}
    for who in "AB":
        for batch in sorted((HERE / "labels" / f"annotator_{who}").glob("batch_*.tsv")):
            for row in read_tsv(batch):
                labels.setdefault(row["id"], {})[who] = row
    answers = [r for r in csv.DictReader((HERE / "queries.csv").open(encoding="utf-8", newline=""))]

    # Which arms each row decided, and which rows a refusal withheld.
    arms_of: dict[str, set] = {}
    withheld: dict[str, set] = {}
    for a in answers:
        if a["status"] == "answered" and a["row_id"]:
            key = (a["query_id"], a["row_id"])
            for task_id, idx in index.items():
                if (idx["query_id"], idx["row_id"]) == key:
                    arms_of.setdefault(task_id, set()).add(a["policy"])
        if a["policy"] == "C" and a["status"] == "refused" and a["c_source"] == "altered_withheld":
            for task_id, idx in index.items():
                if idx["query_id"] == a["query_id"]:
                    withheld.setdefault(task_id, set()).add(a["query_id"])

    # A row decides a score if either annotator's label moves either measure.
    # `is_error` (benchmark.py) fires on WRONG statuses and on a mismatched
    # organism or compound; `is_usable` (keyword_baselines.py) needs
    # ("yes", "same", "usable") exactly, so an `isozyme`, `computed` or
    # `unsure` row is not a wrong answer but is not a usable one either, and
    # the usable rate is the primary outcome's companion measure, which the
    # protocol forbids quoting it without. Testing `in WRONG` alone left the
    # sample's 24 isozyme rows out of this list.
    decisive = {i for i in labels
                if any(labels[i][w]["row_status"] != "usable"
                       or labels[i][w]["organism_match"] != "yes"
                       or labels[i][w]["compound_match"] != "same" for w in "AB")}
    disagreed = {i for i in labels
                 if any(labels[i]["A"][f] != labels[i]["B"][f]
                        for f in ("organism_match", "compound_match", "row_status"))}
    shown = sorted(decisive | disagreed | set(withheld),
                   key=lambda i: hashlib.sha256((str(summary["seed"]) + i).encode()).hexdigest())

    def row_lines(task_id: str, *, blind: bool) -> list[str]:
        t, idx = tasks[task_id], index[task_id]
        out = [f"#### `{task_id}`",
               "",
               f"- asked: **{t['quantity']}** of {t['enzyme_name']} (EC {t['ec']}) "
               f"in *{t['query_organism']}* for {t['query_compound']}",
               f"- the row: *{t['row_organism']}*, {t['row_compound']}, {t['row_value']}",
               f"- BRENDA's commentary: `{t['row_commentary'] or '(none)'}`",
               f"- page: `pages/brenda_{t['ec']}.html.gz`; query `{idx['query_id']}`, row `{idx['row_id']}`"]
        if not blind:
            a, b = labels[task_id]["A"], labels[task_id]["B"]
            out += ["", f"- annotator A: {a['organism_match']} / {a['compound_match']} / "
                        f"**{a['row_status']}**{(' -- ' + a['note']) if a.get('note') else ''}",
                    f"- annotator B: {b['organism_match']} / {b['compound_match']} / "
                    f"**{b['row_status']}**{(' -- ' + b['note']) if b.get('note') else ''}"]
            arms = sorted(arms_of.get(task_id, ()))
            out.append(f"- returned by: {', '.join(arms) if arms else 'no arm (withheld or not chosen)'}")
            if task_id in withheld:
                out.append("- **withheld by the ADR 0184 refusal**: C refused this query; C+ returned this row")
        out.append("")
        return out

    text = [
        "# Third held-out benchmark: rows for human adjudication",
        "",
        "Generated by `paper/heldout3/for_adjudication.py`; do not write into this file, it is",
        "overwritten. Every label shown is **provisional**: two runs of one kind of AI annotator,",
        "checked by no human expert and against no primary paper. Row text is BRENDA's.",
        "",
        f"The sample is {summary['enzymes']} enzymes and {meta['queries']} queries, of which",
        f"{summary['analyses']['primary: annotator A']['queries']} are answerable. Of its",
        f"{len(tasks)} labelled rows, **{len(shown)}** decide a score: a row labelled anything but",
        "usable with a matching organism and compound, a row the two annotators labelled",
        "differently, or a row the ADR 0184 refusal withheld. Every number in `summary.md`",
        "follows from these rows and the arms' answers; the rest of the labels say only that a",
        "plain row was plain.",
        "",
        "## What to do",
        "",
        "1. **Section 1 first, and do not read past it until it is done.** It lists the same rows",
        "   with no label and no policy, so that your reading is your own.",
        "2. For each row answer three questions from the row's own text, and from the cited paper",
        "   where you can get it:",
        "   - `organism_match`: is the row's organism the one asked for? `yes` / `no` / `unsure`",
        "   - `compound_match`: is the row's compound the one asked for? `same` / `different` / `unsure`",
        "   - `row_status`: one of " + ", ".join(f"`{s}`" for s in STATUSES) + ", as",
        "     `labels/GUIDE.md` defines them. `allele` is the class this sample added: a sequence",
        "     variant the row presents as natural rather than made in a laboratory.",
        "   - `note`: free text, no tabs, no quotes. Write `paper read` if you read the paper.",
        "3. Save your answers as `labels/annotator_human/adjudicated.tsv`, tab-separated, with the",
        "   header `id\torganism_match\tcompound_match\trow_status\tnote`, one line per row, ids",
        "   exactly as section 1 gives them.",
        "4. Re-run `benchmark.py score` with your labels in place of an AI annotator's to see what",
        "   they do to the result. The protocol's primary outcome is annotator A's; a human",
        "   annotator is a new analysis, and `PROTOCOL.md` asks that it be reported as one.",
        "",
        f"A specific warning about the primary outcome: it rests on {summary['altered_withheld']['queries']}",
        "queries, whose rows are marked below. If you judge those rows usable, the measured gain of",
        "ADR 0184 becomes a measured cost of the same size, which the registered",
        "`A, tagged counted as usable` analysis already reports.",
        "",
        "## 1. The rows, without labels",
        "",
        f"{len(shown)} rows, in an order fixed by the protocol's seed ({summary['seed']}).",
        "",
    ]
    for task_id in shown:
        text += row_lines(task_id, blind=True)
    text += ["## 2. The same rows, with the AI labels and what each decided", ""]
    for task_id in shown:
        text += row_lines(task_id, blind=False)
    if disagreed:
        text += ["## 3. Where the two annotators differ", "",
                 f"{len(disagreed)} of {len(tasks)} rows. These are the labels least to be trusted.", ""]
        for task_id in sorted(disagreed):
            text += row_lines(task_id, blind=False)
    text += ["## Template", "", "```", "id\torganism_match\tcompound_match\trow_status\tnote"]
    text += [f"{task_id}\t\t\t\t" for task_id in shown]
    text += ["```", ""]
    (HERE / "for_adjudication.md").write_text("\n".join(text), encoding="utf-8")
    print(f"wrote {HERE / 'for_adjudication.md'}: {len(shown)} rows "
          f"({len(decisive)} decisive, {len(disagreed)} disputed, {len(withheld)} withheld)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
