"""The five faults a held-out BRENDA sample found, one test each (ADR 0183).

Version 0.7.1 (commit d324f2e) was run against 39 EC numbers that were never
looked at while the resolver was written. Five of its answers were wrong in a
way the rows themselves prove, and each one is pinned here with the real
commentary that produced it:

1. TAGGED, SILENTLY. "GST fusion UMP-CMP kinase" (EC 2.7.4.14, ref 645162),
   "C-term tagged enzyme" (1.1.1.200, ref 696497) and "N-terminal
   polyhistidine tag" (1.13.12.22, ref 729205) were not read as constructs, so
   8 of 11 answers carried from a tagged row said nothing about it -- and the
   polyhistidine answers carried a reason that was FALSE: the tag was read as
   an added compound and the paper's other tagged row as its untagged control.
2. A SLOW TURNOVER REFUSED. Selection used a lower kcat bound of 1e-3 1/s and
   refused ethanolamine kinase at 0.00016 1/s (2.7.1.82, ref 642040) and
   Drosophila Dicer-2 at 0.0005 1/s (3.1.26.3, ref 716223).
3. THE SUBSTRATE'S MUTATION. "substrate tRNA3Cys isoacceptor 3, containing a
   G57A mutation" (6.1.1.16, ref 687743) withheld a wild-type enzyme's kcat as
   a variant's. G57 is a base of the tRNA.
4. EVERY ROW A PREDICTION. EC 7.2.2.13's only kcat rows for K+ are "predicted,
   in the presence of ... external K+" (ref 675720), and the answer was a bare
   not_found -- which is what an unmeasured enzyme looks like.
5. D-CMP ANSWERED WITH dCMP. The hyphen fold that makes
   "D-fructose-1,6-bisphosphate" and "D-fructose 1,6-bisphosphate" one
   compound also made D-CMP and dCMP one, and the answer was a dCMP row
   50-fold away (2.7.4.14, ref 645162).

Offline: synthetic pages in BRENDA's own markup, carrying the real rows'
values, references and commentary.
"""
from __future__ import annotations

import compound_names
import enzyme_preparation
import row_form
from fallback_logic import resolve_kinetic_value

_TAB_IDS = {"KM Values": "tab12", "Turnover Numbers": "tab44", "Ki Values": "tab49"}


def page(tables: dict) -> str:
    """A BRENDA-shaped page holding `tables` ({label: [row cells, ...]})."""
    nav = "".join(f"<a href=\"javascript:showTable('{_TAB_IDS[label]}')\">{label}</a>"
                  for label in tables)
    body = []
    for label, rows in tables.items():
        cells = "".join(
            f'<div class="row" id="{_TAB_IDS[label]}r{i}">'
            + "".join(f'<div class="cell">{c}</div>' for c in r) + "</div>"
            for i, r in enumerate(rows))
        body.append(f'<div id="{_TAB_IDS[label]}" class="equal">{cells}</div>')
    return f"<html><body><nav>{nav}</nav>{''.join(body)}</body></html>"


def row(value, compound, organism="Homo sapiens", commentary="pH 7.4, 37°C", ref="700001"):
    """One data row, with the value written as BRENDA writes it."""
    text = value if isinstance(value, str) else format(value, ".12f").rstrip("0").rstrip(".")
    return [text, compound, organism, "-", commentary, ref]


def resolve(html, substrate, quantity, organism="Homo sapiens", ec="9.9.9.9", **kw):
    return resolve_kinetic_value(
        ec, organism, substrate, quantity=quantity,
        html_provider=lambda _ec: html, uniprot_provider=lambda _ec, _org: None,
        taxon_id_provider=lambda *_a, **_k: None, search_literature=False, **kw)


# -- 1. The three tag phrasings ------------------------------------------------


class TestACommentaryThatSaysTaggedIsReadAsTagged:
    """`row_form.construct_of` knew "His-tagged" and "GST-fusion" and missed
    the partner-first and terminus-only spellings, which is what 8 of the 11
    tagged answers were carried on."""

    def test_the_three_phrasings_the_benchmark_found_are_constructs(self):
        assert row_form.construct_of("pH 7.4, 37°C, GST fusion UMP-CMP kinase") == (
            "a fusion construct ('GST fusion')")
        assert row_form.construct_of("C-term tagged enzyme") == (
            "a tagged construct ('C-term tagged')")
        assert row_form.construct_of(
            "pH 7.0, 22°C, wild-type enzyme, recombinant enzyme with N-terminal "
            "polyhistidine tag"
        ) == "a tagged construct ('N-terminal polyhistidine tag')"

    def test_untagged_is_not_read_as_tagged(self):
        """"untagged" states that the row IS the native enzyme; reading it as
        tagged would be the same fault pointing the other way."""
        assert row_form.construct_of("C-terminally untagged wild-type enzyme") is None
        assert enzyme_preparation.classify("untagged enzyme, pH 7.4").status == "native"

    def test_the_c_terminal_domain_is_still_an_isolated_domain_not_a_tag(self):
        assert row_form.construct_of("the C-terminal domain").startswith("an isolated domain")

    def test_the_preparation_reader_agrees_with_the_construct_reader(self):
        for text in ("C-term tagged enzyme", "N-terminal polyhistidine tag",
                     "GST fusion UMP-CMP kinase"):
            assert enzyme_preparation.classify(text).status == "tagged", text

    def test_the_answer_from_a_tagged_row_says_so(self):
        """EC 1.1.1.200's two kcat rows (ref 696497) are 202-fold apart and
        both tagged; the answer named neither fact."""
        html = page({"Turnover Numbers": [
            row(0.0011, "D-glucitol-6-phosphate", "Malus domestica",
                "C-term tagged enzyme", "696497"),
            row(0.222, "D-glucitol-6-phosphate", "Malus domestica",
                "N-term tagged enzyme", "696497"),
        ]})
        # Both rows are tagged, so ADR 0184 refuses them unless asked; with
        # the opt-in, the note this test is about must still be there.
        assert not resolve(html, "D-glucitol-6-phosphate", "kcat",
                           organism="Malus domestica").found
        result = resolve(html, "D-glucitol-6-phosphate", "kcat",
                         organism="Malus domestica", allow_altered=True)
        assert result.found
        assert any("tagged construct" in note for note in result.row_notes), result.row_notes

    def test_a_tag_is_not_an_added_compound_whose_control_was_kept(self):
        """Both of ref 729205's rows are tagged. The effector reader took "a
        His tag" for an added compound and the other tagged row for the
        paper's control, so the answer said a tagged row had been passed over
        for an untagged one -- while carrying the tagged row."""
        compound = "[4,5-dihydroxy-10-oxo-3-(3-oxobutanoyl)-9,10-dihydroanthracen-2-yl]acetate"
        html = page({"KM Values": [
            row(0.094, compound, "Streptomyces nogalater",
                "pH 7.0, 22°C, wild-type enzyme, recombinant enzyme with N-terminal "
                "polyhistidine tag", "729205"),
            row(0.14, compound, "Streptomyces nogalater",
                "pH 7.0, 22°C, wild-type enzyme, recombinant enzyme construct with a His "
                "tag at the C-terminus", "729205"),
        ]})
        # Both rows are tagged: refused by default since ADR 0184, so the
        # sentence this test reads is the one the opt-in produces.
        assert not resolve(html, compound, "km",
                           organism="Streptomyces nogalater").found
        result = resolve(html, compound, "km", organism="Streptomyces nogalater",
                         allow_altered=True)
        assert result.found
        because = result.chosen_because or ""
        assert "control without it" not in because, because
        assert "tagged construct" in because, because

    def test_the_effector_reader_itself_never_counts_a_tag_as_added(self):
        """The test above reads the resolver's sentence, and the two real
        commentaries of ref 729205 yield no effectors at all, so it holds
        whatever `_added_compounds` does with a tag. A phrasing the effector
        reader DOES read -- "with GST fusion", against the same paper's
        "without GST fusion" -- pins the clause itself: with it removed, the
        guard ablation's T2 mutation, the list below comes back as
        ['GST fusion'] and nothing in the 2,204 literature tests notices.
        """
        import fallback_logic
        from types import SimpleNamespace

        from effector import extract_effectors

        def entry(commentary):
            return SimpleNamespace(conditions=commentary, reference_id="729205",
                                   effectors=extract_effectors(commentary))

        tagged = entry("pH 7.5, 30°C, with GST fusion")
        control = entry("pH 7.5, 30°C, without GST fusion")
        # The reader does see the tag as an effector; what it must not do is
        # call it a compound the assay added.
        assert [x.compound_text for x in tagged.effectors] == ["GST fusion"]
        assert fallback_logic._added_compounds(tagged, [tagged, control]) == []


# -- 2. A slow turnover is returned with a warning -----------------------------


class TestASlowTurnoverIsReturnedAndFlaggedNotRefused:
    """1e-3 1/s was a selection-only floor; ADR 0003's contract puts the lower
    bound at 1e-6, and the band between them is where the resolver cannot tell
    a processive enzyme from a per-minute unit slip."""

    def test_ethanolamine_kinase_at_0_00016_per_second_is_answered(self):
        html = page({"Turnover Numbers": [
            row("0.00016", "ethanolamine", "Homo sapiens", "", "642040")]})
        result = resolve(html, "ethanolamine", "kcat")
        assert result.found and result.value == 0.00016
        assert result.source == "brenda_exact"

    def test_dicer_2_at_0_0005_per_second_is_answered(self):
        html = page({"Turnover Numbers": [
            row("0.0005", "515 bp dsRNA", "Drosophila melanogaster",
                "wild-type Dicer-2, pH 7.4, 25°C", "716223")]})
        result = resolve(html, "515 bp dsRNA", "kcat", organism="Drosophila melanogaster")
        assert result.found and result.value == 0.0005

    def test_the_answer_says_the_turnover_is_unusually_slow_and_why_to_check(self):
        html = page({"Turnover Numbers": [
            row("0.00016", "ethanolamine", "Homo sapiens", "", "642040")]})
        result = resolve(html, "ethanolamine", "kcat")
        note = " ".join(result.row_notes)
        assert "unusually slow turnover" in note, result.row_notes
        assert "unit slip" in note, result.row_notes

    def test_an_ordinary_turnover_carries_no_such_note(self):
        html = page({"Turnover Numbers": [
            row(61, "D-glucose", "Homo sapiens", "pH 7.6, 30°C", "700002")]})
        result = resolve(html, "D-glucose", "kcat")
        assert result.found and not any("slow turnover" in n for n in result.row_notes)

    def test_a_slow_row_is_passed_over_when_the_pool_holds_faster_ones(self):
        """The case the old floor was reaching for: human carbonic anhydrase's
        1e-06 1/s (ref 729224) beside rows reaching 1.4e6. It is not chosen,
        and the answer says what was passed over."""
        html = page({"Turnover Numbers": [
            row("0.000001", "CO2", ref="729224"), row(13000, "CO2", ref="699246"),
            row(600000, "CO2", ref="775944"), row(1400000, "CO2", ref="696613")]})
        result = resolve(html, "CO2", "kcat")
        assert result.value == 600000
        assert "passed over (1e-06 1/s) for faster rows" in result.chosen_because
        assert not any("slow turnover" in n for n in result.row_notes)

    def test_a_kcat_below_the_physical_bound_is_never_reported(self):
        """Below 1e-6 1/s (ADR 0003's bound) a number is not a turnover rate,
        and lowering the selection floor to that bound did not let it in."""
        html = page({"Turnover Numbers": [
            row("0.0000002", "CO2", "Homo sapiens", "pH 7.4, 25°C", "700003")]})
        result = resolve(html, "CO2", "kcat")
        assert not result.found and result.value is None

    def test_the_selection_floor_is_the_contracts_and_not_a_copy(self):
        import brenda_client
        import fallback_logic
        low, _high, unit = fallback_logic.PLAUSIBLE_FOR_SELECTION["kcat"]
        assert low == brenda_client.KCAT_PLAUSIBLE_MIN_PER_S and unit == "1/s"


# -- 3. A mutation in the substrate --------------------------------------------


class TestAMutationInTheSubstrateIsNotAMutationInTheEnzyme:
    def test_the_trna_rows_of_ec_6_1_1_16_are_answered(self):
        """"substrate tRNA3Cys isoacceptor 3, containing a G57A mutation" --
        G57 is a base of the tRNA, the enzyme is wild type, and the query
        asked for the mutant tRNA."""
        html = page({"Turnover Numbers": [
            row(0.09, "tRNA3CysG57A", "Methanosarcina mazei",
                "value above, substrate tRNA3Cys isoacceptor 3, containing a G57A mutation",
                "687743")]})
        result = resolve(html, "tRNA3CysG57A", "kcat", organism="Methanosarcina mazei")
        assert result.found and result.value == 0.09, result.source

    def test_a_mutation_in_the_enzyme_is_still_withheld(self):
        html = page({"Turnover Numbers": [
            row(0.09, "tRNA3Cys", "Methanosarcina mazei",
                "mutant enzyme E354A, wild-type tRNACys(G15-G48)", "687743")]})
        result = resolve(html, "tRNA3Cys", "kcat", organism="Methanosarcina mazei")
        assert not result.found and result.source == "variant_withheld"

    def test_a_row_naming_both_is_read_as_the_enzymes_mutation(self):
        html = page({"Turnover Numbers": [
            row(0.09, "tRNA3Cys", "Methanosarcina mazei",
                "mutant enzyme N351D, mutant tRNACys(G15-C48)", "687743")]})
        result = resolve(html, "tRNA3Cys", "kcat", organism="Methanosarcina mazei")
        assert not result.found and result.source == "variant_withheld"

    def test_a_wild_type_enzyme_with_a_mutant_substrate_stays_wild_type(self):
        import protein_variant
        assert protein_variant.classify(
            "wild-type enzyme, mutant tRNACys(G15-C48)").status == "wild_type"
        assert protein_variant.classify(
            "value above, substrate tRNA3Cys isoacceptor 3, containing a G57A mutation"
        ).status == "unstated"


    def test_an_enzyme_named_after_its_substrate_is_still_the_enzyme(self):
        """"recombinant enzyme mutant RNase III[DELTAdsRBD]" is a real row of
        EC 3.1.26.3, and the first version of this reader took "mutant RNase"
        for a mutant RNA: an enzyme mutant read as the enzyme as found."""
        import protein_variant
        for text in (
            "recombinant enzyme mutant RNase III[DELTAdsRBD], 37°C, in presence of 25 mM Mg2+",
            "mutant RNase P, pH 7.5",
            "mutant DNase I",
            "mutant DNA polymerase, 37°C",
            "mutant RNA polymerase",
            "mutant tRNA synthetase",
            "mutant tRNA-guanine transglycosylase",
            "mutant peptide deformylase",
        ):
            assert protein_variant.substrate_mutation(text) is None, text
            assert protein_variant.classify(text).status == "variant", text

    def test_the_gap_to_the_mutation_does_not_cross_the_enzyme(self):
        import protein_variant
        text = "substrate tRNACys, mutant enzyme with a G57A substitution"
        assert protein_variant.classify(text).status == "variant"


# -- 4. A pool of nothing but predictions --------------------------------------


class TestAPoolOfNothingButPredictionsSaysSo:
    HTML = page({"Turnover Numbers": [
        row("2.0-8.0", "K+", "Oryctolagus cuniculus",
            "predicted, in the presence of 5.6 mM external K+", "675720"),
        row("3.0-6.0", "K+", "Oryctolagus cuniculus",
            "predicted, in the presence of 15 mM external K+", "675720"),
    ]})

    def test_the_predicted_rows_are_still_not_returned(self):
        result = resolve(self.HTML, "K+", "kcat", organism="Oryctolagus cuniculus")
        assert not result.found and result.value is None

    def test_the_refusal_names_them(self):
        """A bare not_found is what an enzyme nobody has measured looks like.
        These were computed by somebody, which is the fact a reader acts on."""
        result = resolve(self.HTML, "K+", "kcat", organism="Oryctolagus cuniculus")
        assert result.predicted_values, result.search_log
        assert all("675720" in v for v in result.predicted_values)
        assert all("predicted" in v for v in result.predicted_values)

    def test_each_row_is_named_once_though_two_passes_read_the_table(self):
        result = resolve(self.HTML, "K+", "kcat", organism="Oryctolagus cuniculus")
        assert len(result.predicted_values) == len(set(result.predicted_values)) == 2

    def test_the_log_says_the_gap_is_the_method_not_the_search(self):
        result = resolve(self.HTML, "K+", "kcat", organism="Oryctolagus cuniculus")
        assert any("predicted (computed) value" in line for line in result.search_log)

    def test_a_genuine_miss_names_nothing(self):
        html = page({"Turnover Numbers": [
            row(20.1, "Na+/in", "Octopus bimaculatus", "22°C", "720122")]})
        result = resolve(html, "K+", "kcat", organism="Oryctolagus cuniculus")
        assert not result.found and result.predicted_values == []

    def test_the_report_explains_a_prediction_only_refusal(self):
        from lab_report import build_report
        result = resolve(self.HTML, "K+", "kcat", organism="Oryctolagus cuniculus")
        report = build_report(title="t", question="q", resolved={"kcat": result})
        text = report.markdown
        assert "predicted (computed) value" in text, text
        assert "675720" in text

    def test_compose_explains_a_prediction_only_refusal(self):
        from caterva.agents.adapters import to_parameter_source
        result = resolve(self.HTML, "K+", "kcat", organism="Oryctolagus cuniculus")
        source, reason = to_parameter_source("reaction_kcat", result)
        assert source is None
        assert reason.startswith("every row BRENDA holds for this constant states a predicted")
        assert "675720" in reason

    def test_compose_still_says_nothing_found_for_a_genuine_miss(self):
        from caterva.agents.adapters import to_parameter_source
        html = page({"Turnover Numbers": [
            row(20.1, "Na+/in", "Octopus bimaculatus", "22°C", "720122")]})
        result = resolve(html, "K+", "kcat", organism="Oryctolagus cuniculus")
        _source, reason = to_parameter_source("reaction_kcat", result)
        assert reason.startswith("nothing found in BRENDA")


# -- 5. A stereo descriptor is part of the name --------------------------------


class TestDCmpIsNotDcmp:
    def test_the_two_compounds_are_not_one(self):
        assert not compound_names.same_compound("D-CMP", "dCMP")
        assert not compound_names.same_compound("D-dCMP", "dCMP")

    #: Every human D-CMP and dCMP Km row of EC 2.7.4.14, as BRENDA lists them.
    HUMAN_ROWS = [
        row(0.02, "D-CMP", "Homo sapiens", "", "676227"),
        row(0.02, "D-CMP", "Homo sapiens", "pH 7.4, 37°C", "694479"),
        row(0.023, "dCMP", "Homo sapiens",
            "37°C, 196-aa enzyme form, in presence of 8 mM MgATP2-", "645161"),
        row(0.11, "dCMP", "Homo sapiens",
            "pH and temperature not specified in the publication, recombinant wild-type enzyme",
            "739215"),
        row(0.354, "dCMP", "Homo sapiens",
            "37°C, 196-aa enzyme form, in presence of 8 mM MgATP2-", "645161"),
        row(0.513, "dCMP", "Homo sapiens",
            "37°C, 196-aa enzyme form, in presence of 8 mM MgATP2-", "645161"),
        row(0.9, "dCMP", "Homo sapiens", "pH 7.4, 37°C, His-tagged UMP/CMP kinase", "645162"),
        row(0.97, "dCMP", "Homo sapiens",
            "pH and temperature not specified in the publication, recombinant mutant P64T",
            "739215"),
        row(1.1, "dCMP", "Homo sapiens", "pH 7.4, 37°C, GST fusion UMP-CMP kinase", "645162"),
        row(1.1, "dCMP", "Homo sapiens", "", "673598"),
        row(1.31, "dCMP", "Homo sapiens", "pH 8.0, 37°C, wild-type enzyme", "693063"),
    ]

    def test_a_query_for_d_cmp_is_answered_with_a_d_cmp_row(self):
        """The page holds both, 50-fold apart: D-CMP at 0.02 mM (refs 676227,
        694479) and dCMP from 0.023 to 1.31 mM. The answer was dCMP's 1.1 mM
        (ref 645162), under the name D-CMP."""
        result = resolve(page({"KM Values": self.HUMAN_ROWS}), "D-CMP", "km")
        assert result.found and result.value == 0.02, (result.value, result.chosen_because)
        assert result.citation.reference_id == "694479"

    def test_a_query_for_dcmp_is_not_answered_with_a_d_cmp_row(self):
        result = resolve(page({"KM Values": self.HUMAN_ROWS}), "dCMP", "km")
        assert result.found and result.value != 0.02
        assert result.citation.reference_id not in ("676227", "694479")

    def test_every_other_hyphen_still_folds(self):
        assert compound_names.same_compound(
            "D-fructose 1,6-bisphosphate", "D-fructose-1,6-bisphosphate")
        assert compound_names.same_compound("dUMP", "2'-deoxyuridylate")
        assert compound_names.same_compound("L-lactate", "(S)-lactate")
        assert compound_names.same_compound("D-alanine", "D-Ala")
