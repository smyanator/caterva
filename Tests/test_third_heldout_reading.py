"""The third sample's primary outcome must be read the way its protocol says.

`paper/heldout3/PROTOCOL.md`, Outcomes, fixed the reading before any page was
fetched: refusing is said to lower (or raise) the error rate only if the
interval excludes 0, and otherwise the result is "no difference shown". The
interval came out at -1.19 to 0.00, and the first draft of the paper reported
it as a reduction anyway ("removed four errors"). These tests exist because
that mistake was made once: they hold the scorer's own verdict to the rule, and
hold every document that quotes the outcome to the verdict.

They read committed files only and fetch nothing.
"""
import json
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
H3 = ROOT / "paper" / "heldout3"
SUMMARY = json.loads((H3 / "summary.json").read_text(encoding="utf-8"))
READING = SUMMARY["primary_reading"]

#: Every document that quotes the third sample's primary outcome.
QUOTING = (
    "paper/manuscript/main.tex",
    "paper/README.md",
    "CHANGELOG.md",
    "docs/adr/0184-a-value-of-an-altered-enzyme-only-is-refused.md",
)


def test_the_protocol_still_carries_the_rule_the_scorer_applies():
    text = " ".join((H3 / "PROTOCOL.md").read_text(encoding="utf-8").split())
    assert "the error rate only if the interval excludes 0" in text
    assert 'the result is "no difference shown"' in text


def test_the_verdict_follows_from_the_interval():
    low, high = READING["cluster_bootstrap_95"]
    assert READING["interval_excludes_zero"] == (low > 0 or high < 0)
    assert READING["reading"] == (
        "refusing lowers the error rate" if high < 0
        else "refusing raises the error rate" if low > 0
        else "no difference shown")


def test_the_committed_result_is_no_difference_shown():
    """What this sample actually measured, so a later edit cannot quietly
    promote it: the interval ends at exactly 0."""
    assert READING["cluster_bootstrap_95"] == [-1.19, 0.0]
    assert READING["interval_excludes_zero"] is False
    assert READING["reading"] == "no difference shown"
    assert READING["points"] == -0.51


def test_the_boundary_is_not_rounding():
    """A bound of exactly 0 on a difference of whole queries over whole
    queries means resamples that land on 0 outright, not a small number
    rounded to two places. If that share were 0 the bound would be suspect."""
    assert READING["resamples_exactly_zero"] > 0.01
    assert SUMMARY["draws"] == 10_000


def test_the_scores_file_states_the_verdict_where_a_reader_starts():
    head = (H3 / "summary.md").read_text(encoding="utf-8").split("## ")[0]
    assert READING["reading"] in head
    assert "does not exclude 0" in head


@pytest.mark.parametrize("path", QUOTING)
def test_no_document_claims_the_rule_removed_errors(path):
    """`withheld` is what the rule does to an answer; `removed` is a claim
    about the error rate, which this interval does not support."""
    text = " ".join((ROOT / path).read_text(encoding="utf-8", errors="ignore").split())
    for phrase in ("refusing removed", "removed four errors", "removed four wrong answers",
                   "removed 4 wrong answers", "removed four of 791", "removed 4 of 791"):
        assert phrase not in text, f"{path} says {phrase!r}; the primary outcome is {READING['reading']}"


@pytest.mark.parametrize("path", QUOTING)
def test_every_document_that_quotes_the_outcome_gives_the_reading(path):
    text = " ".join((ROOT / path).read_text(encoding="utf-8", errors="ignore").split())
    assert "no difference shown" in text, f"{path} quotes the third sample without its reading"
