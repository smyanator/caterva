"""The highlights file Elsevier asks for at submission.

Five one-line claims, each at most 85 characters including spaces. They are the
first thing an editor reads, and they restate figures that live in the results
JSON, so both the limit and the figures are checked here rather than by eye.
"""
from __future__ import annotations

import json
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
HIGHLIGHTS = ROOT / "paper" / "manuscript" / "HIGHLIGHTS.txt"
#: Elsevier's stated limit for a highlight, counting spaces.
LIMIT = 85


@pytest.fixture(scope="module")
def lines() -> list[str]:
    return [line for line in HIGHLIGHTS.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_there_are_between_three_and_five_highlights(lines):
    assert 3 <= len(lines) <= 5, f"Elsevier asks for 3 to 5; found {len(lines)}"


def test_every_highlight_fits_the_character_limit(lines):
    # Pin the source before filtering it: an empty file would otherwise satisfy
    # "no line is too long" without checking a single line. The vacuous-test
    # guard caught exactly that here.
    assert lines, "the highlights file is empty, so it proves nothing about lengths"
    over = {line: len(line) for line in lines if len(line) > LIMIT}
    assert not over, f"over {LIMIT} characters: {over}"


def test_no_highlight_is_a_stub(lines):
    # A blank or near-blank line would pass the limit test without saying anything,
    # which is the failure the limit test cannot see.
    assert lines, "the highlights file is empty"
    short = [line for line in lines if len(line.split()) < 5]
    assert not short, f"too short to be a claim: {short}"


def test_the_figures_in_the_highlights_match_the_results(lines):
    """Each number quoted here is recomputed from the file it came from."""
    text = " ".join(lines)
    follow = json.loads((ROOT / "paper/results/heldout_followup.json").read_text(encoding="utf-8"))
    pol = follow["annotators"]["A"]["answerable"]["policies"]
    assert f"{pol['B3']['error']['percent']:.1f}%" in text, "the four-word filter's rate is not quoted"
    assert f"{pol['C']['error']['percent']:.1f}%" in text, "the resolver's rate is not quoted"
    assert f"{pol['B5']['error']['percent']:.1f}-" in text, "the extended filter's rate is not quoted"

    gt = json.loads((ROOT / "paper/results/ground_truth_sabiork.json").read_text(encoding="utf-8"))
    rate = gt["disagreements"] / gt["compared"] * 100
    assert f"{rate:.1f}%" in text, f"the SABIO-RK rate ({rate:.1f}%) is not quoted"


def test_the_highlights_do_not_claim_an_advantage_for_the_resolver(lines):
    """The result is a null one. A highlight that oversells it is the likeliest drift."""
    text = " ".join(lines).lower()
    for word in ("outperform", "better than", "improves on", "advantage over", "superior"):
        assert word not in text, f"highlights claim an advantage the data do not support: {word!r}"
