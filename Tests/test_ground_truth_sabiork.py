"""The classifier that reads SABIO-RK's curated enzyme form.

The whole cross-curation comparison turns on one function: given SABIO-RK's
enzyme_description, which of this paper's categories does it name?  Get that
wrong and the disagreement rate measures the classifier rather than the
curators.  These cases are the ones the real data actually contains, taken from
the values seen in the fetched records, plus the ones that would be easy to get
wrong.
"""

from __future__ import annotations

import importlib.util
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "paper" / "adjudication" / "ground_truth_sabiork.py"


@pytest.fixture(scope="module")
def module():
    spec = importlib.util.spec_from_file_location("ground_truth_sabiork", SCRIPT)
    loaded = importlib.util.module_from_spec(spec)
    sys.modules["ground_truth_sabiork"] = loaded
    spec.loader.exec_module(loaded)
    return loaded


def description(**kwargs) -> dict:
    base = {"wildtype": "Wildtype", "mutant_spec": None, "is_recombinant": False}
    base.update(kwargs)
    return base


@pytest.mark.parametrize(
    "spec, wildtype, expected",
    [
        # Seen verbatim in the fetched records.
        (None, "Wildtype", "wildtype"),
        ("None", "Wildtype", "wildtype"),
        ("N-terminal His-tag", "Wildtype", "tagged"),
        ("His-tagged", "Wildtype", "tagged"),
        ("His6-tagged", "Wildtype", "tagged"),
        ("isoenzyme AspRS1", "Wildtype", "isozyme"),
        ("class III", "Wildtype", "isozyme"),
        # Both a mutation and a tag: the mutation is the graver finding and must
        # win. Testing the tag first filed four real records as merely tagged.
        ("R18A His-tagged", "Wildtype", "mutant"),
        ("K386A His-tagged", "Wildtype", "mutant"),
        # The curated field alone is enough, whatever the free text says.
        (None, "Mutant", "mutant"),
        ("", "Mutant", "mutant"),
        # Three-letter substitutions and truncations.
        ("Asp236Asn", "Wildtype", "mutant"),
        ("delta-C-terminal 40 residues", "Wildtype", "mutant"),
        ("truncated form", "Wildtype", "mutant"),
        # Names that look like substitution codes but are not: no position
        # number, so the pattern must not fire. "PS1" and "AspRS2" are real
        # SABIO-RK specs and neither is a mutation.
        ("PS1", "Wildtype", "other-spec"),
        ("PS3", "Wildtype", "other-spec"),
        ("2-HPCL", "Wildtype", "other-spec"),
    ],
)
def test_the_form_classifier_on_the_values_the_data_contains(module, spec, wildtype, expected):
    assert module.form(description(mutant_spec=spec, wildtype=wildtype)) == expected


def test_recombinant_alone_is_not_a_defect(module):
    """Most modern kinetics is recombinant and BRENDA does not mark it.

    Reading is_recombinant as a modification would manufacture disagreement on
    the 52 of 67 probe records that carry it, which is most of them.
    """
    assert module.form(description(is_recombinant=True)) == "wildtype"
    assert module.form(description(is_recombinant=True, mutant_spec="His-tagged")) == "tagged"


def test_a_paper_holding_both_forms_is_indeterminate_not_guessed(module):
    """SABIO-RK holding a wild type and a mutant from one paper settles nothing.

    The row could be either. Calling it either way would pick the answer that
    suits the author, so it must come back mixed and leave the rate.
    """
    entries = [
        {"enzyme_description": description(ec_number="1.1.1.1"),
         "general": {"organism": {"name": "Escherichia coli"}}},
        {"enzyme_description": description(ec_number="1.1.1.1", wildtype="Mutant"),
         "general": {"organism": {"name": "Escherichia coli"}}},
    ]
    verdict, why, n = module.verdict_for(entries, "1.1.1.1", "Escherichia coli")
    assert verdict == "mixed", why
    assert n == 2


def test_an_unanimous_paper_gives_a_verdict_on_both_sides(module):
    def entry(**kw):
        return {"enzyme_description": description(ec_number="2.7.1.1", **kw),
                "general": {"organism": {"name": "Homo sapiens"}}}
    clean, _, _ = module.verdict_for([entry(), entry()], "2.7.1.1", "Homo sapiens")
    assert clean == "wildtype"
    dirty, _, _ = module.verdict_for([entry(wildtype="Mutant"), entry(mutant_spec="His-tagged")],
                                     "2.7.1.1", "Homo sapiens")
    assert dirty == "modified"


def test_a_different_ec_number_is_not_evidence_about_this_row(module):
    entries = [{"enzyme_description": description(ec_number="9.9.9.9"),
                "general": {"organism": {"name": "Homo sapiens"}}}]
    verdict, why, _ = module.verdict_for(entries, "2.7.1.1", "Homo sapiens")
    assert verdict == "no-entry", why


def test_an_unmatched_organism_falls_back_to_the_ec_and_says_so(module):
    """BRENDA and SABIO-RK spell organisms differently often enough to matter.

    Narrowing to the organism only when it leaves something keeps those rows in
    the comparison instead of quietly calling them indeterminate; the report
    records which scope was used so the reader can discount them.
    """
    entries = [{"enzyme_description": description(ec_number="2.7.1.1"),
                "general": {"organism": {"name": "Saccharomyces cerevisiae S288C"}}}]
    verdict, why, n = module.verdict_for(entries, "2.7.1.1", "Saccharomyces cerevisiae")
    assert verdict == "wildtype" and n == 1
    assert "EC only" in why, why


def test_the_clean_and_dirty_sets_do_not_overlap_and_exclude_the_undecidable(module):
    assert not (module.CLEAN & module.DIRTY)
    # unsure and isozyme rows are neither wrong nor usable in this paper's
    # scoring, so they must appear in neither set or they would be scored twice.
    for status in ("unsure", "isozyme"):
        assert status not in module.CLEAN and status not in module.DIRTY
