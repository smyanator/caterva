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


# -- What put 0 at the end of the interval ------------------------------------
#
# A referee pass (2026-12-29) found the manuscript blaming that bound on the
# sample's size. It is the clustering: with the difference confined to k of n
# enzymes, a resample draws none of the carriers with probability (1 - k/n)^n,
# and while that is above 0.025 the 97.5th percentile is 0 whatever the effect
# size. The scorer computes it; these tests hold the scorer to the arithmetic
# and the manuscript to the scorer.

CLUSTERING = READING["clustering"]


def test_the_scorer_counts_the_enzymes_the_difference_falls_in():
    assert CLUSTERING["enzymes_the_difference_falls_in"] == 3
    assert CLUSTERING["of_enzymes"] == SUMMARY["enzymes"] == 80
    assert CLUSTERING["which_enzymes"] == ["2.5.1.34", "3.4.24.15", "3.5.1.25"]


def test_the_chance_of_drawing_no_carrier_is_the_binomial_one():
    k, n = CLUSTERING["enzymes_the_difference_falls_in"], CLUSTERING["of_enzymes"]
    assert CLUSTERING["chance_a_resample_draws_none_of_them"] == round((1 - k / n) ** n, 4)
    # And it is what the 10,000 resamples actually did, within sampling noise.
    assert abs(READING["resamples_exactly_zero"]
               - CLUSTERING["chance_a_resample_draws_none_of_them"]) < 0.01


def test_the_interval_could_not_have_excluded_zero():
    """The point the manuscript now makes: the pre-registered test was
    unsatisfiable at this clustering, so its null says nothing about size."""
    assert CLUSTERING["interval_could_exclude_zero"] is False
    assert CLUSTERING["chance_a_resample_draws_none_of_them"] > 0.025
    assert READING["interval_excludes_zero"] is False
    # One carrier further apart and the test would have been free to fire.
    n = CLUSTERING["of_enzymes"]
    assert (1 - 4 / n) ** n < 0.025


def test_the_manuscript_blames_the_clustering_and_not_the_sample_size():
    tex = " ".join((ROOT / "paper/manuscript/main.tex").read_text(encoding="utf-8").split())
    assert "too small to show a benefit of this size" not in tex, (
        "the manuscript is back to blaming the sample's size for a bound the clustering fixes")
    assert "neither the sample's size nor the effect's" in tex
    assert "4.7\\% for 3 of 80" in tex


def test_the_one_flag_contrast_is_reported_and_is_not_the_joint_one():
    """C++ differs from C in two opt-ins, so C minus C++ cannot be read as the
    variant rule's own effect; C+ minus C++ moves one flag."""
    A = SUMMARY["analyses"]["primary: annotator A"]
    joint, one_flag = A["C_minus_C++"]["wrong_per_query"], A["C+_minus_C++"]["wrong_per_query"]
    primary = A["C_minus_C+"]["wrong_per_query"]
    assert abs(joint - (primary + one_flag)) < 0.02, (joint, primary, one_flag)
    tex = " ".join((ROOT / "paper/manuscript/main.tex").read_text(encoding="utf-8").split())
    assert "C+ minus C++ is $-$1.64 points" in tex
    assert "that is their joint effect" in tex
