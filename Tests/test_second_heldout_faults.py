"""Rows the second held-out benchmark showed being returned without a word
(paper/heldout2, 2026-12-26). Every commentary here is a row of a committed page.

These pages are development data from now on: nothing measured on them after
these fixes is evidence that Caterva improved.
"""
import csv
import gzip
import pathlib

import pytest

from brenda_client import KM_TABLE_LABEL, TURNOVER_TABLE_LABEL, parse_brenda_km_html
from effector import extract_effectors
from fallback_logic import _best_evidenced, _row_notes
from row_form import altered_protein, construct_of, construct_sentence, named_variant

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGES = ROOT / "paper" / "heldout2"


@pytest.mark.parametrize("commentary, what", [
    ("recombinant enzyme, 50 mM Tris-HCl, 0.2% octyl-beta-D-glucopyranoside, pH 8.0 at 37°C", "surfactant"),
    ("in sodium acetate buffer (50 mM, pH 5.0), 0.05% Triton X-100", "surfactant"),
    ("purified enzyme in amphipol, at pH 7.4 and 37°C", "surfactant"),
    ("pH 7.4, 37°C, amphiphilic system", "surfactant"),
    ("purified enzyme in lauryl maltose neopentyl glycol detergent micelles, at pH 7.4 and 37°C", "surfactant"),
    ("enzyme in situ, toluene-treated cells", "permeabilised cells"),
    ("catalytic alliinase-specific variable domain of the heavy chain of a heavy-chain antibody "
     "VHH C-10, pH 7.0, 35°C", "catalytic antibody"),
    ("for Sf/YCF1-His vesicles", "tagged"),
    ("isolated NBD1/NBD2 mixture, pH 8.0, 25°C", "isolated domain"),
    ("pH 7.5, nucleotide binding domain 1 and 2", "named domain"),
    ("37°C, reaction with the the NBF1+R segment (nucleotide binding domain 1 and regulatory domain)",
     "isolated domain"),
    ("pH 7.5, 35°C, in deoxycholate/dimyristoylphosphatidylcholine 1:1", "surfactant"),
    ("0.88 mM ceramide, 1.5% beta-octylglucoside, 20 mM MOPS, pH 7.2", "surfactant"),
    ("pH 7.5, 10 mM CHAPS", "surfactant"), ("pH 7.5, 0.05% DDM", "surfactant"),
    ("pH 7.5, 0.02% Nonidet P-40", "surfactant"),
])
def test_an_altered_preparation_is_named(commentary, what):
    assert what in (construct_of(commentary) or "")


@pytest.mark.parametrize("commentary", [
    "pH and temperature not specified in the publication, in absence of Brij 35",
    "pH 7.4, 37°C, without 0.05% Triton X-100",
    "pH 7.4, 0% Triton X-100", "pH 7.4, 0.0% SDS", "10% SDS-PAGE", "substrate 10 mM cholate",
    "purified catalytic subunit of PKA with anti-FLAG antibody",
    "hydrolysis of peptide Arg8-His9, pH 7", "substrate ABC12-His", "not permeabilized cells",
    "non-permeabilized cells", "unpermeabilized cells", "impermeabilized cells",
    "pH 7.5, inhibition by antibody",
    "substrate Ala-His2-Gly", "substrate GP120-His-Ala",
])
def test_a_control_or_a_substrate_is_not(commentary):
    assert construct_of(commentary) is None


def test_a_compound_opening_with_a_locant_after_a_bare_amount_is_read():
    """EC 3.4.11.4, returned as the plain enzyme's kcat."""
    (found,) = extract_effectors(
        "presence of 0.001 4-(4-[[4-(trifluoromethyl)phenyl]methyl]phenyl)-1,3-thiazol-2-ylamine, pH 7.2, 30°C")
    assert found.compound_text.startswith("4-(4-[[4-(trifluoromethyl)phenyl]") and found.presence == "present"


def test_a_natural_variant_is_said_and_is_not_called_a_mutant():
    """Human methionine synthase reductase, EC 1.16.1.8: ten of Caterva's 40
    wrong answers. I22/S175 is a polymorphism, so the row is said, not withheld."""
    html = gzip.decompress((PAGES / "pages" / "brenda_1.16.1.8.html.gz").read_bytes()).decode("utf-8", "replace")
    rows = [e for e in parse_brenda_km_html(html, "1.16.1.8", [], None, require_substrate_match=False,
                                            table_label=KM_TABLE_LABEL) if e.conditions == "variant I22/S175"]
    assert rows
    for row in rows:
        notes = " ".join(_row_notes(row, "km"))
        assert "one named variant of the enzyme ('variant I22/S175')" in notes and "mutant" not in notes


def test_a_named_variant_is_not_said_to_be_natural():
    """"enzyme variant D9" (A. niger monoamine oxidase, ref 764280) is an evolved
    mutant written the same way as the human polymorphism above."""
    assert named_variant("pH 7.8, 30°C, enzyme variant D9") == "variant D9"
    assert not any(named_variant(x) for x in ("splice variant A1", "deletion variant D15", "variant A222V", "variant 2"))


def test_a_detergent_is_not_said_to_make_another_enzyme():
    assert "not the native enzyme" not in construct_sentence("pH 7.4, 0.01% Triton X-100")
    both = construct_sentence("recombinant six-His tagged enzyme, 0.2% octyl-beta-D-glucopyranoside")
    assert "tag" in both and "not the native enzyme" in both and "surfactant" in both


@pytest.mark.parametrize("ec, organism, compound, quantity, value, not_value", [
    # Every row of the paper is in octyl glucoside; one enzyme is tagged.
    ("5.1.99.4", "Mycobacterium tuberculosis", None, "kcat", 450, 358),
    # Full-length CFTR is there in amphipol (0.27) and with nothing stated (0.1);
    # calling amphipol an alteration must not leave a mixture of two of its
    # domains as "the native enzyme".
    ("5.6.1.6", "Homo sapiens", "ATP", "km", 0.1, 0.00331),
])
def test_a_detergent_does_not_put_a_tagged_enzyme_or_a_fragment_first(
        ec, organism, compound, quantity, value, not_value):
    page = gzip.decompress((PAGES / "pages" / f"brenda_{ec}.html.gz").read_bytes()).decode("utf-8", "replace")
    label = KM_TABLE_LABEL if quantity == "km" else TURNOVER_TABLE_LABEL
    rows = [e for e in parse_brenda_km_html(page, ec, [], None, require_substrate_match=False, table_label=label)
            if e.organism == organism and (compound is None or e.substrate == compound)]
    if compound is None:
        name = next(e.substrate for e in rows if e.km_value == value)
        rows = [e for e in rows if e.substrate == name]
    assert {value, not_value} <= {e.km_value for e in rows}
    best, _, _ = _best_evidenced(rows, [], "exact", organism, None, quantity=quantity)
    assert best.km_value == value and not altered_protein(best.conditions)


def test_the_saved_answers_are_the_ones_the_scores_were_made_from():
    """The scores belong to the resolver of 70b0011. A later resolver answers
    differently, so its answers must not replace these."""
    import json
    assert json.loads((PAGES / "run_meta.json").read_text())["commit"].startswith("70b0011")
    lines = list(csv.DictReader((PAGES / "queries.csv").open(encoding="utf-8")))
    summary = json.loads((PAGES / "summary.json").read_text())["analyses"]["primary: annotator A"]
    answered = sum(x["policy"] == "C" and x["kind"] == "answerable" and bool(x["row_id"]) for x in lines)
    assert answered == summary["policies"]["C"]["answered"] == 786
