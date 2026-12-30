"""The label provenance must stay true to the repository, and must not be faked.

An AI-labelled benchmark stands or falls on whether a reader can see what the
annotator was told.  These tests pin that record to the files it describes, and
pin the one field nobody can fill in from the repository so it cannot be quietly
replaced by a plausible-looking guess.
"""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
import pathlib
import re
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "paper" / "adjudication" / "make_provenance.py"
REPORT = ROOT / "paper" / "results" / "model_provenance.json"
GUIDE_SUBMISSION = ROOT / "paper" / "manuscript" / "SUBMISSION_GUIDE.md"

#: SHA-256 of the empty string.  Hashing an empty prompt once gave two samples
#: this value and the report looked complete, so it is named and refused.
EMPTY_SHA = hashlib.sha256(b"").hexdigest()


def load(name: str, path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def report() -> dict:
    if not REPORT.exists():
        pytest.skip("provenance report not built")
    return json.loads(REPORT.read_text())


def test_the_report_can_be_rebuilt_from_the_repository(report):
    """Re-running the generator must reproduce what is committed, bar the commit."""
    done = subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    fresh = json.loads(REPORT.read_text())
    # Nothing is popped: the report no longer names HEAD, so regenerating it
    # must reproduce it byte for byte. Naming HEAD made the file dirty after
    # every commit and forced this test to ignore a field.
    assert fresh == report, "the committed provenance no longer matches the files it describes"


def test_every_prompt_hash_is_of_real_text(report):
    assert report["samples"], "no samples recorded"
    for name, entry in report["samples"].items():
        assert entry.get("prompt_sha256"), f"{name}: no prompt hash"
        assert entry["prompt_sha256"] != EMPTY_SHA, f"{name}: hashed the empty string"
        assert entry["prompt_words"] > 50, f"{name}: prompt of {entry['prompt_words']} words is not a prompt"
        assert entry.get("prompt_recorded_as"), f"{name}: does not say where the prompt text was found"


def test_the_recorded_prompt_hash_matches_the_guide_on_disk(report):
    generator = load("make_provenance", SCRIPT)
    for name, entry in report["samples"].items():
        text = (ROOT / entry["guide_file"]).read_text()
        assert generator.digest(text) == entry["guide_sha256"], f"{name}: guide file changed"
        prompt, shape = generator.prompt_text(text)
        assert generator.digest(prompt) == entry["prompt_sha256"], f"{name}: prompt text changed"
        assert shape == entry["prompt_recorded_as"]


def test_the_annotator_agreement_matches_a_direct_recount(report):
    """Recount the A-versus-B differences here, without the generator's helpers.

    The agreement is the only quantity in the report that is not a hash or a
    count of files, so it is the one worth recomputing independently.
    """
    for name, entry in report["samples"].items():
        recorded = entry.get("agreement_A_vs_B")
        if not recorded:
            continue
        here = ROOT / entry["labels_directory"]
        runs = {}
        for side in ("A", "B"):
            rows = {}
            for tsv in sorted((here / f"annotator_{side}").glob("*.tsv")):
                with open(tsv) as handle:
                    for row in csv.DictReader(handle, delimiter="\t"):
                        if row.get("id"):
                            rows[row["id"]] = row
            runs[side] = rows
        shared = set(runs["A"]) & set(runs["B"])
        assert len(shared) == recorded["rows_in_both"], f"{name}: shared-row count"
        for field, stated in recorded["by_field"].items():
            differ = sum(1 for i in shared if runs["A"][i].get(field) != runs["B"][i].get(field))
            assert differ == stated["differ"], f"{name}/{field}: {differ} differ, report says {stated['differ']}"


def test_the_model_is_not_invented(report):
    """The annotator model is unrecorded; nothing may fill it in by guessing.

    If the author fills it in with a real identifier this test is satisfied by
    the explicit-record branch. What it refuses is the middle ground: a field
    that reads like an answer while the note still says nothing was recorded.
    """
    model = report["annotator_model"]
    note = report.get("annotator_model_note", "")
    # Unconditional first: whichever state the field is in, both it and its note
    # must say something. Putting every assertion inside the branch made this
    # test unable to fail on a report that simply dropped the fields, which the
    # vacuous-test guard caught.
    assert isinstance(model, str) and model.strip(), "annotator_model must not be blank"
    assert note.strip(), "annotator_model_note must say which state the field is in"
    unrecorded = "NOT RECORDED" in model
    expected = (
        ["must supply this before submission"] if unrecorded
        else []
    )
    for phrase in expected:
        assert phrase in model, f"the placeholder must say what is owed: {phrase!r} missing"
    if unrecorded:
        assert "not guess" in note, "the note must say the field is not guessed at"
    else:
        assert len(model) > 3, "a filled-in model field must name something"
        assert "no model identifier" not in note.lower(), (
            "the model field names a model but the note still says none was recorded; "
            "update the note when you fill the field in"
        )


def test_the_paper_is_not_marked_ready_while_the_model_is_unrecorded(report):
    """The submission guide may not call the blocking item done on a placeholder.

    This is the test that makes the empty field cost something. Without it the
    placeholder is a comment; with it, the checklist cannot be ticked until a
    human supplies what only a human knows.
    """
    if "NOT RECORDED" not in report["annotator_model"]:
        pytest.skip("the model has been recorded; this test no longer binds")
    if not GUIDE_SUBMISSION.exists():
        pytest.skip("no submission guide")
    text = GUIDE_SUBMISSION.read_text()
    # Match the item, not its prefix. A plain substring test read the ticked
    # sub-item "1.2a" (provenance recorded bar the model) as the ticked item
    # "1.2" (the model itself) and failed on a guide that was telling the truth.
    ticked = re.search(r"-\s*\[[xX]\]\s*1\.2(?![0-9a-zA-Z])", text)
    assert not ticked, (
        "the submission guide ticks item 1.2 (model provenance) while annotator_model is "
        f"still a placeholder: {ticked.group(0) if ticked else ''!r}. "
        "Fill in the model, or leave the item unticked."
    )


def test_the_report_names_no_commit_at_all(report):
    """No commit hash belongs in this file, and two attempts proved it.

    Recording HEAD made the file dirty the instant it was committed. Recording
    the last commit that touched the labels then disagreed between this machine
    and CI, which clones shallowly, so `git log` over those paths answered
    differently there. The labels are pinned by a hash of their own bytes,
    which is identical on any clone at any depth.
    """
    for field in ("code_commit", "labels_last_changed_in_commit"):
        assert field not in report, (
            f"{field} is a commit hash: it either goes stale on commit or differs on a "
            "shallow clone. Pin the labels by content instead."
        )
    assert report["samples"], "no samples recorded"
    digests = {}
    for name, entry in report["samples"].items():
        assert entry.get("labels_sha256"), f"{name}: labels are not pinned by content"
        digests[name] = entry["labels_sha256"]
    assert len(set(digests.values())) == len(digests), (
        f"two samples share a label digest, so one is not hashing its own files: {digests}"
    )


def test_the_label_digest_is_of_the_label_files(report):
    """Recompute each digest here, independently of the generator's helper."""
    import hashlib as _hashlib
    for name, entry in report["samples"].items():
        here = ROOT / entry["labels_directory"]
        sha = _hashlib.sha256()
        for tsv in sorted(here.rglob("*.tsv")):
            sha.update(str(tsv.relative_to(ROOT)).encode("utf-8"))
            sha.update(b"\0")
            sha.update(tsv.read_bytes())
        assert sha.hexdigest() == entry["labels_sha256"], f"{name}: label digest does not match the files"
