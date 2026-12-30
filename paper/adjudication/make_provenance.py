"""Write down, from the repository itself, how the benchmark's labels were made.

A reader cannot judge an AI-labelled benchmark without knowing what the
annotator was, what it was told, what it was shown, and what it was not shown.
Section 2's referees asked for that and they were right to.

Everything here is computed from files in the repository rather than typed, so
it cannot drift from them: the guide text and its hash, the dates, the task and
file counts, and the measured agreement between the two annotator runs.

ONE FIELD IS DELIBERATELY EMPTY.  `annotator_model` is not recorded anywhere in
this repository, and this file will not invent one.  It is written as a
placeholder that the author must replace before submission, and
Tests/test_model_provenance.py fails while the placeholder is still a
placeholder and the submission guide marks the paper ready.  An empty field a
test refuses to pass is better than a plausible guess, which is the one failure
mode an honesty-focused paper cannot afford.
"""

from __future__ import annotations

import csv
import hashlib
import json
import pathlib
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[2]
PAPER = ROOT / "paper"
OUT = PAPER / "results" / "model_provenance.json"

PLACEHOLDER = "NOT RECORDED IN THIS REPOSITORY --- the author must supply this before submission"

SAMPLES = {
    "sample1": {"dir": "heldout", "instructed": "2026-12-24", "supplement_instructed": "2026-12-26"},
    "sample2": {"dir": "heldout2", "instructed": "2026-12-26"},
    "sample3": {"dir": "heldout3", "instructed": "2026-12-27"},
}

#: The prompt text inside a GUIDE.md.  Sample 1's guide quotes the instructions
#: as a blockquote; samples 2 and 3 write them as the body of the document under
#: a heading.  Hashing only the blockquote gave samples 2 and 3 the SHA-256 of
#: the empty string, which is what caught this: the fallback is to take the
#: whole file below its first heading, minus its own prose preamble.
QUOTED = re.compile(r"(?m)^> ?(.*)$")


def prompt_text(text: str) -> tuple:
    """The instruction text a guide records, and how it was found.

    Returns the text and a word naming the shape it was found in, so the report
    says which it used rather than leaving the reader to guess from a hash.
    """
    quoted = [line for line in QUOTED.findall(text) if line.strip()]
    if quoted:
        return "\n".join(quoted).strip(), "blockquote"
    body = text.split("\n", 1)[1] if "\n" in text else ""
    return body.strip(), "document body"


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def label_rows(path: pathlib.Path) -> dict:
    """Every labelled row under one annotator directory, keyed by id."""
    rows = {}
    if not path.is_dir():
        return rows
    for tsv in sorted(path.glob("*.tsv")):
        with open(tsv) as handle:
            for row in csv.DictReader(handle, delimiter="\t"):
                if row.get("id"):
                    rows[row["id"]] = row
    return rows


def agreement(a: dict, b: dict) -> dict:
    """How far the two annotator runs agree, measured rather than asserted.

    Reported on three axes because they carry different weight: the row's
    status is what the error rate turns on, the other two gate answerability.
    An earlier draft reported only that the two tables were identical, which
    looked like a copied column; counting the differing rows is what showed the
    identity was real.
    """
    shared = sorted(set(a) & set(b))
    out = {"rows_in_both": len(shared), "rows_only_in_a": len(set(a) - set(b)),
           "rows_only_in_b": len(set(b) - set(a)), "differing_rows": [], "by_field": {}}
    for field in ("organism_match", "compound_match", "row_status"):
        differ = [i for i in shared if (a[i].get(field) or "") != (b[i].get(field) or "")]
        out["by_field"][field] = {"differ": len(differ),
                                  "agreement": (len(shared) - len(differ)) / len(shared) if shared else None}
        for i in differ:
            out["differing_rows"].append({"id": i, "field": field,
                                          "a": a[i].get(field), "b": b[i].get(field)})
    return out


def label_commit(paths: list) -> str:
    """The last commit that touched the label files themselves.

    Not HEAD. Recording HEAD made this file dirty after every single commit,
    because the file names the commit it was written at and that changes the
    moment it is committed. The commit that last changed the labels is stable,
    is what a reader actually wants, and git already records the rest.
    """
    try:
        done = subprocess.run(["git", "log", "-1", "--format=%H", "--"] + [str(x) for x in paths],
                              cwd=ROOT, capture_output=True, text=True, check=True)
        return done.stdout.strip() or "unknown"
    except Exception:
        return "unknown"


def main() -> int:
    report = {
        "what_this_is": "How the benchmark's row labels were produced, computed from the repository.",
        "annotator_kind": "an AI assistant, run twice as two independent annotators (A and B)",
        "annotator_model": PLACEHOLDER,
        "annotator_model_note": (
            "No model identifier, version or date-stamp was recorded at labelling time, and this "
            "file does not guess one. Until the author fills it in, every rate resting on these "
            "labels is reproducible only in its procedure, not in its annotator."
        ),
        "what_the_annotator_was_shown": [
            "the task id, EC number, enzyme name and quantity asked (Km, kcat or Ki)",
            "the organism and compound asked for",
            "the BRENDA row's own organism, compound, value and commentary text",
        ],
        "what_the_annotator_was_not_shown": [
            "any policy's output, including the resolver's",
            "Caterva's own row classifiers, which it was told not to call",
            "the other annotator run's labels",
            "which rows would later be drawn for adjudication",
        ],
        "samples": {},
    }

    for name, meta in SAMPLES.items():
        here = PAPER / meta["dir"] / "labels"
        guide = here / "GUIDE.md"
        entry = {"labels_directory": str(here.relative_to(ROOT)), "instructed": meta["instructed"]}
        if "supplement_instructed" in meta:
            entry["supplement_instructed"] = meta["supplement_instructed"]
        if guide.exists():
            text = guide.read_text()
            prompt, shape = prompt_text(text)
            if not prompt:
                raise SystemExit(f"{guide}: no prompt text found; refusing to hash an empty string")
            entry["guide_file"] = str(guide.relative_to(ROOT))
            entry["guide_sha256"] = digest(text)
            entry["prompt_sha256"] = digest(prompt)
            entry["prompt_words"] = len(prompt.split())
            entry["prompt_recorded_as"] = shape
        annotators = {}
        for run in sorted(p for p in here.glob("*annotator_*") if p.is_dir()):
            rows = label_rows(run)
            annotators[run.name] = {"files": len(list(run.glob("*.tsv"))), "labelled_rows": len(rows)}
        entry["annotator_runs"] = annotators
        a, b = label_rows(here / "annotator_A"), label_rows(here / "annotator_B")
        if a and b:
            entry["agreement_A_vs_B"] = agreement(a, b)
        report["samples"][name] = entry

    report["labels_last_changed_in_commit"] = label_commit(
        [PAPER / meta["dir"] / "labels" for meta in SAMPLES.values()]
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=1))
    print(f"written: {OUT}")
    for name, entry in report["samples"].items():
        agree = entry.get("agreement_A_vs_B") or {}
        runs = ", ".join(f"{k}={v['labelled_rows']}" for k, v in entry["annotator_runs"].items())
        status = (agree.get("by_field") or {}).get("row_status") or {}
        print(f"  {name}: instructed {entry['instructed']}; prompt {entry.get('prompt_words','?')} words "
              f"(sha {str(entry.get('prompt_sha256'))[:12]}); {runs}")
        if status:
            print(f"            A vs B on row_status: {status['differ']} of {agree['rows_in_both']} rows differ")
    print(f"\nannotator_model: {report['annotator_model']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
