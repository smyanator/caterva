"""The faults the held-out benchmark found in the resolver, one test each.

`paper/results/` records what Caterva at commit d324f2e did on 39 enzymes it
had never been tuned on. Its errors and refusals were read one by one
(2026-12-26) and each fault below is a real row of those pages, which are
committed under `paper/heldout/pages/`. Every test fails on that commit.

These pages are development data from now on: passing here says the faults are
fixed, not that Caterva is more accurate. That needs enzymes it has not seen.
"""
from __future__ import annotations

import csv
import gzip
import functools
from pathlib import Path

import pytest

import row_form
from brenda_client import KM_TABLE_LABEL, _organism_of_row, organism_matches, parse_brenda_km_html, substrate_matches
from compound_names import same_compound
from effector import extract_effectors
from enzyme_preparation import classify as preparation
from fallback_logic import resolve_kinetic_value
from protein_variant import classify
from test_literature_quality import page, row

ROOT = Path(__file__).resolve().parents[1]
PAGES = ROOT / "paper" / "heldout" / "pages"


@functools.lru_cache(maxsize=4)
def heldout(ec: str) -> str:
    return gzip.decompress((PAGES / f"brenda_{ec}.html.gz").read_bytes()).decode("utf-8", "replace")


def ask(html_or_ec: str, organism: str, compound: str, quantity: str, **extra):
    html = html_or_ec if "<" in html_or_ec else heldout(html_or_ec)
    ec = "1.1.1.1" if "<" in html_or_ec else html_or_ec
    return resolve_kinetic_value(ec, organism, compound, html_provider=lambda _ec: html,
                                 uniprot_provider=lambda *_: None, taxon_id_provider=lambda *_: None,
                                 search_literature=False, quantity=quantity, **extra)


# -- Rows the parser lost or misread ------------------------------------------

def test_no_measurement_is_lost_for_the_shape_of_its_organisms_name():
    """153 rows of the 39 pages were dropped for it, among them every
    "Bacillus sp." and "Escherichia coli K-12". Of the single-valued Km rows
    among them, only those whose organism is "unidentified" stay out. (Ranges
    beside a single value stay out too, on purpose:
    `_ranges_only_where_alone`.)"""
    listed = [r for r in csv.DictReader((ROOT / "paper/results/heldout_parser_misreads.csv").open())
              if r["kind"] == "not_yielded" and r["value_kind"] == "number" and r["quantity"] == "km"]
    lost = []
    for ec in sorted({r["ec"] for r in listed}):
        got = {(e.km_value, e.organism) for e in parse_brenda_km_html(
            heldout(ec), ec, [], None, require_substrate_match=False, table_label=KM_TABLE_LABEL)}
        lost += [r["page_organism"] for r in listed
                 if r["ec"] == ec and (float(r["page_value"]), r["page_organism"]) not in got]
    assert len(listed) > 80 and set(lost) <= {"unidentified"}


def test_a_compound_with_a_binomials_shape_is_the_rows_compound():
    rows = [e for e in parse_brenda_km_html(heldout("1.1.3.17"), "1.1.3.17", [], None,
                                            require_substrate_match=False)
            if e.organism in ("Alcaligenes sp.", "Cylindrocarpon didymum")]
    assert "Betaine aldehyde" in {e.substrate for e in rows}
    assert not any(e.organism == "Betaine aldehyde" for e in rows)


def test_markup_inside_a_cell_does_not_join_its_words():
    organisms = {e.organism for e in parse_brenda_km_html(
        heldout("1.1.1.122"), "1.1.1.122", [], None, require_substrate_match=False)}
    assert "Ovis aries aries" in organisms and "Ovis ariesaries" not in organisms


def test_an_unnamed_species_is_matched_by_its_whole_name():
    assert organism_matches("Bacillus sp. (in: firmicutes)", "Bacillus sp.")
    assert organism_matches("Bacillus sp. 1011", "Bacillus sp. 1011")
    assert not organism_matches("Bacillus sp. 1011", "Bacillus sp.")
    assert organism_matches("Escherichia coli K-12", "Escherichia coli")
    # The note tells two genera of one name apart.
    assert not organism_matches("Bacillus sp. (in: Phasmatodea)", "Bacillus sp. (in: firmicutes)")


def test_the_substrate_chooser_finds_the_organism_the_search_finds(monkeypatch):
    from caterva.compose import defaults

    monkeypatch.setattr(defaults, "_page", heldout)
    monkeypatch.setattr(defaults, "_PARSED", {})
    assert len(defaults.table_rows("3.2.1.54", "km", "Bacillus sp.")) == 9


def test_a_row_naming_no_organism_does_not_borrow_its_compound():
    cells = ("5", "Betaine aldehyde", "{}", "-", "pH 7.0", "700001")
    for nobody in ("unidentified", "-"):
        assert _organism_of_row([c.format(nobody) for c in cells]) is None


# -- Tags, fusions and altered preparations -----------------------------------

@pytest.mark.parametrize("commentary", [
    "C-term tagged enzyme", "N-term tagged enzyme",
    "pH 7.0, 22°C, wild-type enzyme, recombinant enzyme with N-terminal polyhistidine tag",
    "recombinant enzyme construct with a His tag at the C-terminus",
    "recombinant His6-tagged enzyme", "recombinant (His)6-tagged enzyme", "6xHis-tagged enzyme",
    "recombinant His-taggged enzyme",
])
def test_every_way_the_pages_write_a_tag_is_a_tag(commentary):
    assert "a tagged construct" in (row_form.construct_of(commentary) or "")


@pytest.mark.parametrize("commentary, label", [
    ("pH 7.4, 37°C, GST fusion UMP-CMP kinase", "a fusion construct"),
    ("recombinant enzyme after removal of the C-terminal domain, pH 7.5", "an isolated domain"),
    ("S-nitrosoglutathione treated enzyme", "a chemically modified enzyme"),
    ("enzyme purified from plants exposed to simulated acid rain", "an organism under"),
    ("wild-type Dicer-2 in presence of protein R2D2 at equimolar level", "another protein present"),
])
def test_an_altered_preparation_is_named(commentary, label):
    assert label in (row_form.construct_of(commentary) or "")


@pytest.mark.parametrize("commentary", [
    "untagged enzyme", "recombinant non-phosphorylated enzyme, pH 8.0, 37°C", "untreated enzyme",
    "non-treated enzyme", "enzyme without His tag",
    "recombinant enzyme, His-tag removed", "after removal of the His-tag", "recombinant enzyme, absence of His-tag",
    "N-terminal tag removed", "N-terminal polyhistidine tag removed by thrombin", "His-tag cleaved off",
    "after cleavage of the GST-tag", "not treated enzyme", "non treated enzyme", "mock-treated enzyme",
    "buffer-treated enzyme, control", "acid-treated protein substrate", "with GST fusion c-Jun as substrate",
    "phosphorylated protein as substrate", "phosphorylated substrate peptide", "wild-type enzyme, pH 7.4", "short-term stability tested",
    "in the presence of protein kinase inhibitor", "in the presence of 1 mg/ml protein",
])
def test_an_unaltered_enzyme_is_not_called_altered(commentary):
    assert row_form.construct_of(commentary) is None


def test_a_tag_is_not_a_compound_added_to_the_assay():
    assert extract_effectors("recombinant enzyme construct with a His tag at the C-terminus") == []
    assert [e.compound_text for e in extract_effectors("with NADH, pH 7")] == ["NADH"]


@pytest.mark.parametrize("commentary, added", [
    ("pH 7.5, in the presence of 0.1 mM inhibitory peptide from the C-terminus of the R2 subunit", "peptide"),
    ("in the presence of tagged calmodulin, pH 7.5", "calmodulin"),
    ("in the presence of His-tagged cyclin A", "cyclin"),
    ("recombinant enzyme with His-tag in the presence of 5 mM fructose 1,6-bisphosphate", "fructose"),
])
def test_what_is_added_to_the_assay_is_not_mistaken_for_a_tag(commentary, added):
    assert any(added in e.compound_text for e in extract_effectors(commentary))


def test_a_truncated_enzyme_is_not_carried_as_the_whole_one():
    html = page({"Turnover Numbers": [
        row(0.5, "X", commentary="enzyme after removal of the C-terminal domain, pH 7.5", ref="700001"),
        row(20, "X", commentary="full-length enzyme, pH 7.5", ref="700001")]})
    assert ask(html, "Homo sapiens", "X", "kcat").value == 20


def test_the_phosphorylation_state_is_said_and_not_ranked():
    """Neither form is "the native enzyme": a kinase is often active only
    when phosphorylated."""
    state = row_form.phosphorylation_state
    assert state("recombinant phosphorylated enzyme, pH 8.0, 37°C") == "phosphorylated"
    for text in ("recombinant non-phosphorylated enzyme", "unphosphorylated kinase",
                 "un-phosphorylated enzyme", "dephosphorylated enzyme"):
        assert state(text) == "unphosphorylated"
    assert state("phosphorylated kinase substrate peptide") is None
    html = page({"Turnover Numbers": [row(20, "X", commentary="phosphorylated kinase, pH 7.5", ref="700001"),
                                      row(0.02, "X", commentary="unphosphorylated kinase, pH 7.5", ref="700001")]})
    r = ask(html, "Homo sapiens", "X", "kcat")
    assert "native" not in (r.chosen_because or "") and any("phosphorylated form" in n for n in r.row_notes)
    assert r.wide_spread


def test_the_two_readers_of_a_tag_agree():
    for text in ("C-term tagged enzyme", "enzyme with N-terminal polyhistidine tag"):
        assert preparation(text).status == "tagged"
    for text in ("His-tag removed", "N-terminal tag removed", "after cleavage of the GST-tag"):
        assert preparation(text).status == "unstated"


def test_the_row_without_a_fusion_partner_is_taken_or_the_fusion_is_said():
    """EC 2.7.4.14: a GST fusion was carried as the native enzyme's row."""
    r = ask("2.7.4.14", "Homo sapiens", "UMP", "kcat")
    assert r.found
    assert "GST fusion" not in (r.commentary or "") or any("fusion" in n for n in r.row_notes)


def test_a_tagged_row_is_not_called_the_control_without_a_tag():
    """EC 1.13.12.22: both rows are tagged, and the report said one was
    passed over "for the same paper's control without it"."""
    for q in ("km", "kcat"):
        for e in parse_brenda_km_html(heldout("1.13.12.22"), "1.13.12.22", [], None,
                                      require_substrate_match=False,
                                      table_label="KM Values" if q == "km" else "Turnover Numbers"):
            if "tag" not in (e.conditions or ""):
                continue
            # Refused by default since ADR 0184; the wording is of a carried row.
            assert ask("1.13.12.22", e.organism, e.substrate, q).source == "altered_withheld"
            r = ask("1.13.12.22", e.organism, e.substrate, q, allow_altered=True)
            assert r.found and "control without it" not in (r.chosen_because or "")
            assert any("tagged construct" in n for n in r.row_notes)


# -- Whose mutation it is ------------------------------------------------------

def test_a_mutation_of_the_substrate_is_not_the_enzymes():
    text = "value above, substrate tRNA3Cys isoacceptor 3, containing a G57A mutation"
    # The clause says whose mutation it is ("substrate ..."), so it is read as
    # the substrate's whatever compound was asked for: the merge with ADR
    # 0183's branch made that reading the one the code follows.
    assert classify(text).status == "unstated"
    assert classify(text, "tRNA3CysG57A").status == "unstated"
    # The enzyme's own mutation still counts, whatever the compound is.
    assert classify("mutant enzyme G57A", "tRNA3CysG57A").kind == "mutant"
    assert classify("K10R, containing a G57A mutation", "tRNA3CysG57A").evidence == "K10R"
    r = ask("6.1.1.16", "Methanosarcina mazei", "tRNA3CysG57A", "kcat")
    assert r.found and r.value == 0.09


def test_an_engineered_loop_is_a_variant():
    assert classify("APOBEC3A loop 1 lengthening, pH 7.5, 37°C").kind == "mutant"
    for text in ("binding to loop 1, pH 7.5", "stem-loop deletion in the RNA substrate",
                 "RNA substrate, anticodon loop replacement", "substrate with loop insertion"):
        assert classify(text).status == "unstated"


def test_compose_reads_whose_mutation_it_is_too():
    from types import SimpleNamespace

    from caterva.compose.__main__ import _a_variant

    text = "value above, substrate tRNA3Cys isoacceptor 3, containing a G57A mutation"
    assert not _a_variant(SimpleNamespace(conditions=text, compound="tRNA3CysG57A"))
    assert _a_variant(SimpleNamespace(conditions="mutant enzyme G57A", compound="tRNA3CysG57A"))


# -- One compound's name for another's ----------------------------------------

def test_the_d_form_of_a_nucleotide_is_not_the_deoxynucleotide():
    for n in ("CMP", "ATP", "GDP"):
        assert not same_compound(f"D-{n}", f"d{n}") and not substrate_matches(f"d{n}", f"D-{n}")
        assert same_compound(f"D-{n}", n)
    # "D-dCMP" keeps its descriptor: the deoxy namesake is the molecule it is
    # being told apart from (test_heldout_followup.py's TestDCmpIsNotDcmp).
    assert not same_compound("D-dCMP", "dCMP") and not same_compound("L-CMP", "CMP")
    assert same_compound("dCMP", "2'-deoxycytidylate")
    r = ask("2.7.4.14", "Homo sapiens", "D-CMP", "km")
    chosen = {e.substrate for e in parse_brenda_km_html(heldout("2.7.4.14"), "2.7.4.14", [], "Homo sapiens",
                                                        require_substrate_match=False)
              if e.km_value == r.value and e.reference_id == r.citation.reference_id
              and e.conditions == r.commentary}
    assert chosen and chosen <= {"CMP", "D-CMP"}


# -- Slow enzymes (ADR 0183) ---------------------------------------------------

@pytest.mark.parametrize("ec, organism, compound, value", [
    ("2.7.1.82", "Homo sapiens", "ethanolamine", 0.00016),
    ("3.1.26.3", "Drosophila melanogaster", "515 bp dsRNA", 0.0005),
])
def test_a_slow_turnover_that_is_all_there_is_is_carried_and_said(ec, organism, compound, value):
    r = ask(ec, organism, compound, "kcat")
    assert r.found and r.value == value
    assert any("unusually slow turnover" in n and "unit slip" in n for n in r.row_notes)


def test_a_slow_row_beside_an_ordinary_one_is_still_passed_over():
    html = page({"Turnover Numbers": [row(0.0005, "X", ref="700001"), row(12, "X", ref="700002")]})
    r = ask(html, "Homo sapiens", "X", "kcat")
    assert r.value == 12
    assert any("turning over below 0.001 1/s" in line and "0.0005 1/s" in line
               for line in r.search_log)


def test_slow_rows_with_nothing_faster_are_carried_not_refused():
    """Bacillus RNase P on a human pre-tRNA: 1.1e-05 and 5.6e-05 1/s, both
    ref 655044, and both below the warning bound. Neither is refused."""
    r = ask("3.1.26.5", "Bacillus subtilis", "human pre-tRNATyr", "kcat")
    assert r.found and r.value in (1.1e-05, 5.6e-05)
    assert any("unusually slow turnover" in n and "unit slip" in n for n in r.row_notes)


# -- Rows that were computed ----------------------------------------------------
#
# The field is `predicted_values` since this branch was merged with the one
# whose ADR 0183 named it that; `Tests/test_heldout_followup.py` holds that
# branch's tests for the same rows, and these keep the two surfaces this
# branch added: the adapter's sentence and the cross-species path.

def test_a_refusal_says_when_every_row_was_computed():
    from caterva.agents.adapters import to_parameter_source

    html = page({"Turnover Numbers": [row(2, "X", commentary="predicted, 5.6 mM external K+", ref="700001")]})
    r = ask(html, "Homo sapiens", "X", "kcat")
    assert not r.found and r.source == "not_found"
    assert r.predicted_values == ['2 1/s (BRENDA ref 700001, "predicted")']
    assert any("states a predicted (computed) value" in line for line in r.search_log)
    assert "predicted (computed)" in to_parameter_source("reaction_kcat", r)[1]


def test_a_refusal_naming_other_organisms_still_says_the_rows_were_computed():
    html = page({"Turnover Numbers": [row(2, "X", commentary="predicted", ref="700001"),
                                      row(3, "X", organism="Mus musculus", ref="700002")]})
    r = ask(html, "Homo sapiens", "X", "kcat")
    assert r.source == "cross_species_withheld"
    assert r.predicted_values == ['2 1/s (BRENDA ref 700001, "predicted")']


def test_a_computed_row_beside_a_measured_one_is_not_mentioned():
    html = page({"Turnover Numbers": [row(2, "X", commentary="predicted", ref="700001"),
                                      row(3, "X", ref="700002")]})
    r = ask(html, "Homo sapiens", "X", "kcat")
    assert r.value == 3 and r.predicted_values == []
