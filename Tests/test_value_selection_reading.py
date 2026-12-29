"""The two halves of a lookup must not be reported as one.

Section 7 of the manuscript separates admitting rows from choosing among them.
Three referees made the same objection independently: the keyword baselines
return the FIRST surviving row and BRENDA lists a query's matching rows in
ascending order, so they return the smallest surviving constant, while the
resolver prefers rows and then takes a median -- and the attribution outcome
cannot see that difference, because it judges what a row describes, not what it
says. `paper/heldout/median_baselines.py` answers the objection by running each
filter twice on the first sample, holding the words fixed and moving only the
pick.

These tests hold that section to its data: that the median variant is a
like-for-like comparison (same refusals, same words), that the direction of the
value shift is what the ascending order forces, that the attribution cost is
reported with its sign, and that nothing in the repository upgrades a post hoc
descriptive result into a registered one.

They read committed files only and fetch nothing.
"""
import json
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
MEDIAN = json.loads((ROOT / "paper" / "results" / "heldout_median_baselines.json").read_text(encoding="utf-8"))
SHIFT = MEDIAN["value_shift"]
ARMS = MEDIAN["annotators"]["A"]
FILTERS = ("B2", "B3", "B4", "B5")


def test_the_experiment_is_declared_post_hoc() -> None:
    """It is registered by no protocol, and the file has to say so itself."""
    assert MEDIAN["post_hoc"] is True
    text = (ROOT / "paper" / "heldout" / "median_baselines.py").read_text(encoding="utf-8")
    assert "Post hoc and descriptive" in text
    assert "No protocol registers an outcome about values" in text


@pytest.mark.parametrize("arm", FILTERS)
def test_both_variants_answer_the_same_queries(arm: str) -> None:
    """Only the pick may differ, or the comparison is not like for like."""
    assert ARMS[f"{arm}-first"]["answered"] == ARMS[f"{arm}-median"]["answered"]


@pytest.mark.parametrize("arm", FILTERS)
def test_the_median_survivor_is_never_the_smaller_value(arm: str) -> None:
    """Ascending order forces this; a failure means the order assumption broke."""
    assert SHIFT[arm]["median_is_lower"] == 0
    assert SHIFT[arm]["geometric_mean_ratio"] > 1


@pytest.mark.parametrize("arm", FILTERS)
def test_the_value_shift_is_counted_over_rows_that_actually_differ(arm: str) -> None:
    """higher + lower + equal must exhaust the pairs whose values both parse."""
    s = SHIFT[arm]
    assert s["median_is_higher"] + s["median_is_lower"] + s["same_value"] == s["both_values_parse"]
    assert s["both_values_parse"] <= s["different_row"] <= s["several_survivors"] <= s["answered"]


@pytest.mark.parametrize("arm", ("B3", "B5"))
def test_taking_the_median_costs_on_the_attribution_score(arm: str) -> None:
    """The trade is the point of the section: it must not be reported as free."""
    first, median = ARMS[f"{arm}-first"], ARMS[f"{arm}-median"]
    assert median["errors"] > first["errors"], "the section claims a cost; the data no longer shows one"
    added = median["errors"] - first["errors"]
    gained = median["error_classes"]["altered"] - first["error_classes"]["altered"]
    assert added == gained, "the added errors are no longer all altered rows, so the explanation is stale"


def test_the_manuscript_states_the_cost_and_not_only_the_gain() -> None:
    """A reader must meet both halves in the same paragraph."""
    text = (ROOT / "paper" / "manuscript" / "main.tex").read_text(encoding="utf-8")
    assert "The attribution score does not reward it" in text
    assert "The first survivor is the smallest one" in text
    paragraph = text[text.index("The attribution score does not reward it"):]
    paragraph = paragraph[:paragraph.index("\n\n")]
    assert "costs" in paragraph and "altered" in paragraph


def test_the_section_says_which_samples_it_could_not_run_on() -> None:
    """Samples 2 and 3 labelled only returned rows, so the arm is not scoreable."""
    text = (ROOT / "paper" / "manuscript" / "main.tex").read_text(encoding="utf-8")
    assert "the only one that labelled every matching row" in text
    assert "15 more rows labelled" in text


def test_the_first_sample_is_also_reported_per_query_asked() -> None:
    """Otherwise Table 3 cannot be compared with Tables 5 and 6 at all."""
    asked = MEDIAN["errors_over_queries_asked"]["annotator_A"]
    for arm in ("B1", "B2", "B3", "B5", "C"):
        assert asked[arm]["asked"] == MEDIAN["queries"] == 382
        assert 0 <= asked[arm]["errors"] <= asked[arm]["asked"]
    # Per query asked can only be lower than per query answered, never higher.
    assert asked["C"]["errors"] == 17 and asked["B3"]["errors"] == 16
