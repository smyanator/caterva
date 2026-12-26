"""ADR 0184: a value measured only on an altered enzyme is refused unless
asked for, and the refusal names the values and what each measured.

The rows are BRENDA's where a reference is given with an organism's name; the
others are made to isolate one step and say so. Everything runs offline.
"""
from __future__ import annotations

import pytest

import row_form
from fallback_logic import resolve_kinetic_pair, resolve_kinetic_value
from fixture_lineages import fixture_lineage_provider
from lab_report import build_report
from test_ki_mode_resolution import PAGES, QUINOLINE, TAXA
from test_row_quality import page, pair, row, value

S, ORG = "pyruvate", "Homo sapiens"
TAGGED = "His-tagged enzyme, pH 7.5, 25°C"


def km(*rows, organism=ORG, **extra):
    return value("1.1.1.27", organism, S, "km", page({"KM Values": list(rows)}), **extra)


def quinoline(**kw):
    """Human LDH and the quinoline sulfonamide, BRENDA ref 739793: two Ki
    rows, both of a "recombinant His-tagged enzyme"."""
    kw.setdefault("organism", ORG)
    return resolve_kinetic_value(
        "1.1.1.27", substrate=QUINOLINE, quantity="ki", html_provider=PAGES.__getitem__,
        uniprot_provider=lambda *_: None, taxon_id_provider=TAXA.get, search_literature=False, **kw)


class TestTheRefusal:
    def test_it_names_every_value_and_what_it_measured(self):
        r = quinoline()
        assert not r.found and r.value is None and r.source == "altered_withheld"
        assert r.altered_values_available == [
            "0.00059 mM: a tagged construct ('His-tagged') (BRENDA ref 739793)",
            "0.00252 mM: a tagged construct ('His-tagged') (BRENDA ref 739793)"]

    def test_the_opt_in_returns_the_value_and_still_says_what_it_is(self):
        r = quinoline(allow_altered=True)
        assert r.found and r.value == 0.00059
        assert any("tagged construct" in n for n in r.row_notes)
        assert r.altered_values_available == []

    def test_a_row_of_the_enzyme_itself_is_taken_and_nothing_is_refused(self):
        plain = row(0.9, S, ORG, "pH 7.5, 25°C", "1")
        for extra in ({}, {"allow_altered": True}):
            r = km(row(0.1, S, ORG, TAGGED, "2"), plain, **extra)
            assert r.found and r.value == 0.9 and r.altered_values_available == []

    def test_a_row_another_check_rejected_is_not_brought_back(self):
        """The only untagged row was assayed with an inhibitor present, which
        is not the enzyme's Km either."""
        r = km(row(0.1, S, ORG, TAGGED, "2"),
               row(0.9, S, ORG, "in presence of inhibitor oxamate, pH 7.5, 25°C", "1"))
        assert r.source == "altered_withheld"
        assert [v.split()[0] for v in r.altered_values_available] == ["0.1"]

    @pytest.mark.parametrize("said", [
        "GST fusion protein, pH 7.5, 25°C", "truncated enzyme, pH 7.5, 25°C",
        "chimeric enzyme, pH 7.5, 25°C", "variant I22/S175, pH 7.5, 25°C",
        "multidrug-resistant HIV-1 protease, pH 5.6"])
    def test_each_kind_is_refused(self, said):
        assert km(row(0.1, S, ORG, said, "2")).source == "altered_withheld"
        assert km(row(0.1, S, ORG, said, "2"), allow_altered=True).value == 0.1


class TestWhatIsStillCarried:
    @pytest.mark.parametrize("said", [
        "sulfated enzyme, pH 7.5, 25°C", "refolded enzyme, pH 7.5, 25°C",
        "HIV-1 subtype C protease, pH 4.7, 37°C"])
    def test_a_form_that_may_be_the_enzyme(self, said):
        assert row_form.altered_enzyme(said) is None
        r = km(row(0.1, S, ORG, said, "2"))
        assert r.found and r.value == 0.1

    def test_every_exempt_label_is_one_the_reader_can_give(self):
        given = {what for _, what in row_form._CONSTRUCTS}
        assert row_form.MAY_BE_THE_ENZYME <= given
        assert not row_form.MAY_BE_THE_ENZYME & row_form.ASSAY_LABELS

    def test_a_modification_the_row_says_left_this_quantity_unchanged(self):
        """BRENDA writes it for human AChE: "attachment of polyethylene glycol
        side chains to lysine residues does not alter the Km value" (ADR
        0092). The clause names one quantity, so it excuses only that one."""
        said = "PEGylated enzyme, the modification does not alter the Km value, pH 8, 27°C"
        r = km(row(0.09, S, ORG, said, "2"))
        assert r.found and r.value == 0.09
        kcat = value("1.1.1.27", ORG, S, "kcat", page({"Turnover Numbers": [row(9, S, ORG, said, "2")]}))
        assert kcat.source == "altered_withheld"

    def test_one_value_for_the_wild_type_and_the_tagged_enzyme(self):
        """EC 7.1.2.1, ref 246931, found by replaying the first benchmark."""
        r = km(row(1.0, S, ORG, "wild type enzyme and histidine-tagged enzyme", "2"))
        assert r.found and r.value == 1.0
        assert row_form.altered_enzyme("wild-type enzyme and mutant enzyme, both His-tagged")
        assert row_form.altered_enzyme("wild-type and mutant His-tagged enzyme")
        assert row_form.altered_enzyme("recombinant His-tagged wild-type enzyme")

    def test_the_plain_enzyme_written_with_non_or_not_is_not_altered(self):
        """EC 1.5.8.3, ref 655081: "pH 7.5, 37°C, non-immobilized enzyme" is
        the free-enzyme control beside the same paper's immobilized row. It
        was refused, and the refusal called it immobilised."""
        plain = "pH 7.5, 37°C, non-immobilized enzyme"
        r = km(row(1.9, S, ORG, plain, "655081"),
               row(1.3, S, ORG, "pH 7.5, 37°C, immobilized enzyme", "655081"))
        assert r.found and r.value == 1.9
        for said in (plain, "non-truncated enzyme", "untagged enzyme", "not pegylated"):
            assert row_form.altered_enzyme(said) is None, said

    def test_a_tag_the_row_says_is_absent_or_gone_is_not_altered(self):
        for said in ("recombinant enzyme lacking His-tag, pH 7.5",
                     "His-tag proteolytically removed, pH 7.5", "devoid of His-tag",
                     "GST fusion protein cleaved with thrombin",
                     "enzyme cleaved from GST fusion protein",
                     "His-tagged enzyme, tag removed", "MBP fusion partner removed"):
            assert row_form.altered_enzyme(said) is None, said
        assert km(row(1.0, S, ORG, "recombinant enzyme lacking His-tag, pH 7.5", "2")).value == 1.0

    def test_a_tagged_or_truncated_SUBSTRATE_is_not_the_enzyme(self):
        """EC 2.4.1.68, ref 441442, says only "His-tagged substrate"; the
        wording is ordinary for kinases, proteases and ligases."""
        for said in ("His-tagged substrate", "with GST-tagged c-Jun as substrate, pH 7.5",
                     "in the presence of His-tagged cyclin A, pH 7.5",
                     "with truncated substrate, pH 7.5"):
            assert row_form.altered_enzyme(said) is None, said
        # The enzyme's own tag, named the same way, still counts.
        assert row_form.altered_enzyme(
            "pH 7.0, 22°C, wild-type enzyme, recombinant enzyme with N-terminal polyhistidine tag")

    def test_any_named_tag_is_a_tag(self):
        """Which tag a row named decided whether it was refused."""
        for said in ("GFP-tagged enzyme, pH 7.5", "StrepII-tagged enzyme", "Myc-tagged enzyme",
                     "HA-tagged enzyme", "V5-tagged enzyme", "thioredoxin-tagged enzyme",
                     "affinity-tagged enzyme", "FLAG epitope-tagged",
                     "pH 7.4, 37°C, isoenzyme His-SULT2B1a"):
            assert "tag" in (row_form.altered_enzyme(said) or ""), said

    def test_a_truncation_written_without_the_word_truncated(self):
        """Real rows: EC 7.1.2.1 ref 688065, EC 4.1.1.15 ref 666116, EC
        2.7.1.1 ref 640236. They were carried as the whole enzyme."""
        for said in ("wild-type lacking C-terminal 40 amino acids, pH 6.5",
                     "isoform GAD67, lacking aminoterminal 70 amino acids",
                     "catalytically active 51 kDa C fragment of hexokinase, versus ATP"):
            assert row_form.altered_enzyme(said), said

    def test_a_chemical_modification_both_readers_now_agree_on(self):
        """enzyme_preparation called these modified; altered_enzyme did not."""
        for said in ("biotinylated enzyme, pH 7.5", "carbamylated enzyme",
                     "PEGylated enzyme", "fluorescein-labeled enzyme"):
            assert row_form.altered_enzyme(said), said
        # "attachment of polyethylene glycol side chains" is left to
        # enzyme_preparation: the AChE row that says the attachment does not
        # alter the Km value is the native enzyme's Km (ADR 0092).
        assert row_form.altered_enzyme(
            "attachment of polyethylene glycol side chains to lysine residues") is None

    def test_a_native_metal_strain_or_subunit_is_not_an_alteration(self):
        """Copper is nitrite reductase's own metal; a drug-resistant strain's
        resistance usually lies in another gene; a complex with the enzyme's
        own other subunit is the holoenzyme."""
        for said in ("Cu-NIR", "Cu-SOD, pH 7", "nickel enzyme, pH 7",
                     "enzyme from multidrug-resistant Staphylococcus aureus, pH 7",
                     "alpha subunit in complex with the subunit beta"):
            assert row_form.altered_enzyme(said) is None, said
        for said in ("Co-substituted ADH", "metal-substituted enzyme",
                     "drug-resistant HIV-1 protease",
                     "in complex with monomer from Trypanosoma cruzi, pH 7.4, 25°C"):
            assert row_form.altered_enzyme(said), said

    def test_allowing_variants_does_not_lose_the_variant_row_to_a_tagged_one(self):
        """Setting the admitted variant row aside left only the tagged row,
        which was then refused: allowing variants turned a carried value into
        a refusal (the review of this ADR)."""
        rows = [row(0.1, S, ORG, "variant I22/S175, pH 7.5, 25°C", "2"),
                row(0.9, S, ORG, "His-tagged enzyme, pH 7.5, 25°C", "3")]
        r = value("1.1.1.27", ORG, S, "km", page({"KM Values": rows}), allow_variants=True)
        assert r.found and r.value == 0.1

    def test_a_no_effect_clause_excuses_only_what_it_is_about(self):
        """"truncated enzyme, PEGylation does not alter the Km value" says
        nothing about the truncation, and was carried whole."""
        said = "truncated enzyme, PEGylation does not alter the Km value, pH 7.5, 25°C"
        assert not km(row(0.1, S, ORG, said, "2")).found

    def test_it_comes_before_an_altered_row(self):
        r = km(row(0.1, S, ORG, TAGGED, "2"), row(0.9, S, ORG, "refolded enzyme, pH 7.5, 25°C", "1"))
        assert r.found and r.value == 0.9


class TestMutantsAskedFor:
    def test_allowing_variants_carries_a_named_variant_not_a_tag(self):
        assert km(row(0.1, S, ORG, "variant I22/S175, pH 7.5", "2"), allow_variants=True).value == 0.1
        assert km(row(0.1, S, ORG, TAGGED, "2"), allow_variants=True).source == "altered_withheld"

    def test_allowing_altered_does_not_carry_a_mutant(self):
        r = km(row(0.1, S, ORG, "mutant enzyme D168A, pH 7.5", "2"), allow_altered=True)
        assert r.source == "variant_withheld"


class TestAPair:
    def test_each_half_is_refused_on_its_own_rows(self):
        html = page({"KM Values": [row(0.1, S, ORG, TAGGED, "2")],
                     "Turnover Numbers": [row(50, S, ORG, "pH 7.5, 25°C", "3")]})
        k, c = pair("1.1.1.27", ORG, S, html)
        assert k.source == "altered_withheld" and c.value == 50
        k, c = pair("1.1.1.27", ORG, S, html, allow_altered=True)
        assert (k.value, c.value) == (0.1, 50)

    def test_one_paper_is_not_a_reason_to_take_its_tagged_rows(self):
        html = page({"KM Values": [row(0.1, S, ORG, TAGGED, "2"), row(0.9, S, ORG, "pH 7.5, 25°C", "3")],
                     "Turnover Numbers": [row(50, S, ORG, TAGGED, "2"), row(70, S, ORG, "pH 7.5, 25°C", "4")]})
        for extra in ({}, {"allow_altered": True}):
            k, c = pair("1.1.1.27", ORG, S, html, **extra)
            assert (k.value, c.value) == (0.9, 70)


class TestAnotherOrganism:
    MOUSE = dict(organism="Mus musculus", lineage_provider=fixture_lineage_provider)

    def test_the_withheld_list_says_whose_rows_are_all_altered(self):
        r = quinoline(**self.MOUSE)
        assert r.source == "cross_species_withheld"
        assert r.cross_species_organisms_available == [ORG]
        assert r.cross_species_altered_only == [ORG]
        assert quinoline(**self.MOUSE, allow_altered=True).cross_species_altered_only == []

    def test_allowing_the_species_alone_still_refuses_and_names_it(self):
        r = quinoline(**self.MOUSE, allow_cross_species=True)
        assert r.source == "altered_withheld"
        assert r.altered_values_available[0] == (
            "0.00059 mM: a tagged construct ('His-tagged') (Homo sapiens, BRENDA ref 739793)")
        r = quinoline(**self.MOUSE, allow_cross_species=True, allow_altered=True)
        assert r.found and r.source == "brenda_cross_species" and r.value == 0.00059

    def test_altered_rows_of_the_organism_are_not_replaced_by_another_species(self):
        rows = (row(0.1, S, ORG, TAGGED, "2"), row(0.9, S, "Mus musculus", "pH 7.5, 25°C", "1"))
        assert km(*rows, allow_cross_species=True).source == "altered_withheld"


class TestAMode:
    def test_a_model_of_the_mode_is_refused_with_that_modes_row_only(self):
        r = quinoline(inhibition_mode="noncompetitive", model_substrate="pyruvate")
        assert r.source == "altered_withheld"
        assert [v.split()[0] for v in r.altered_values_available] == ["0.00252"]

    def test_compare_mode_says_the_default_would_refuse(self):
        r = resolve_kinetic_value(
            "1.1.1.27", ORG, QUINOLINE, quantity="ki", html_provider=PAGES.__getitem__,
            uniprot_provider=lambda *_: None, taxon_id_provider=TAXA.get, search_literature=False,
            compare_mode="noncompetitive", model_substrate="pyruvate")
        assert r.source == "altered_withheld"


def test_the_lab_report_says_why_and_lists_the_values():
    said = build_report(title="t", question="q", resolved={"ki": quinoline()})
    assert "measured on an altered enzyme" in said.markdown and "0.00059 mM" in said.markdown


def test_a_pair_takes_the_argument():
    k, _ = resolve_kinetic_pair("1.1.1.27", ORG, S, html_provider=lambda _: page(
        {"KM Values": [row(0.1, S, ORG, TAGGED, "2")]}), uniprot_provider=lambda *_: None,
        taxon_id_provider=lambda *_: None, search_literature=False, allow_altered=True)
    assert k.value == 0.1


class TestComposeItself:
    """`caterva compose` through the agents' scout and the real resolver, on
    the committed LDH page (as test_ki_mode_resolution.TestTheCommand)."""

    ARGS = ["Michaelis-Menten with a noncompetitive inhibitor", "--subject", "1.1.1.27",
            "--organism", ORG, "--substrate", S, "--inhibitor", QUINOLINE,
            "--no-analysis", "--no-simulate", "--no-ranking"]

    @pytest.fixture
    def compose(self, monkeypatch, capsys):
        from caterva.agents import scouts
        from caterva.compose.__main__ import main

        real = scouts.brenda_resolver
        monkeypatch.setattr(scouts, "brenda_resolver", lambda **kw: real(
            html_provider=PAGES.__getitem__, uniprot_provider=lambda *_: None,
            taxon_id_provider=TAXA.get, search_literature=False))

        def run(*flags):
            main([*self.ARGS, *flags])
            return capsys.readouterr().out
        return run

    def test_the_ki_is_a_placeholder_and_the_report_lists_the_row_and_the_flag(self, compose):
        out = compose()
        assert "0.00252 mM: a tagged construct ('His-tagged') (BRENDA ref 739793)" in out
        assert "Pass --allow-altered to use one" in out
        assert "| `reaction_Ki` | 0.00252 mM | literature" not in out

    def test_the_flag_carries_it_and_the_report_says_what_it_measured(self, compose):
        out = compose("--allow-altered")
        assert "| `reaction_Ki` | 0.00252 mM | literature (Homo sapiens) | BRENDA ref 739793 |" in out
        assert "tagged construct" in out

    def test_any_mode_says_the_default_would_refuse_for_it(self, compose):
        assert "0.00059 mM: a tagged construct" in compose("--any-mode")


class TestWhoSaysIt:
    def test_the_adapter_lists_six_rows_of_many(self):
        from caterva.agents.adapters import to_parameter_source

        rows = [row(0.1 * i, S, ORG, TAGGED, str(i)) for i in range(1, 10)]
        _, reason = to_parameter_source("reaction_Km", km(*rows))
        assert "BRENDA ref 6); and 3 more" in reason and "ref 7)" not in reason

    def test_a_rate_comparison_says_it_too(self):
        from caterva.rates.literature import _refused_reason

        said = _refused_reason(quinoline())
        assert "only for an altered enzyme" in said and "0.00059 mM" in said

    def test_the_studio_row_carries_the_list(self):
        from caterva.studio.adapters.constants import constant_row

        out = constant_row("Ki", "ki", quinoline().model_dump())
        assert out["found"] is False and len(out["altered_available"]) == 2
