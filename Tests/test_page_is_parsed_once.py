"""One lookup builds the tree of its BRENDA page once.

The hexokinase page was built three times per Km lookup (the Km rows, the
Ki table's inhibitors, the papers' isoforms), about 3 s each. That was most
of the time gapClassification.test.ts and frontDoorRouteCoverage.test.ts
spent before they timed out in CI on 2026-11-21, with every request answered
from a recording. Counted here rather than timed: a time limit would fail on
a slow machine for no defect.
"""
from __future__ import annotations

import gzip
import pathlib

import brenda_client
import fallback_logic
import row_form

PAGE = pathlib.Path(__file__).parent / "fixtures" / "recorded" / "brenda_2.7.1.1.html.gz"


def _count_parses(monkeypatch) -> list:
    built = []
    real = brenda_client.BeautifulSoup

    def counted(html, parser):
        built.append(parser)
        return real(html, parser)

    monkeypatch.setattr(brenda_client, "BeautifulSoup", counted)
    brenda_client.page_soup.cache_clear()
    for memo in ("_PAPER_ISOFORMS", "_INHIBITOR_KEYS", "_ACTIVATOR_KEYS"):
        monkeypatch.setattr(fallback_logic, memo, {})
    return built


def test_a_km_lookup_parses_its_page_once(monkeypatch):
    built = _count_parses(monkeypatch)
    html = gzip.decompress(PAGE.read_bytes()).decode("utf-8")
    entries = fallback_logic._brenda_entries(
        "2.7.1.1", "Homo sapiens", "D-glucose",
        lambda ec: html, lambda *a, **k: None, lambda *a, **k: None,
    )
    assert entries, "the recorded page holds human glucose rows"
    # The count means nothing unless the readers that used to parse again ran.
    assert fallback_logic._PAPER_ISOFORMS and fallback_logic._INHIBITOR_KEYS
    assert any(fallback_logic._PAPER_ISOFORMS.values())
    assert built == ["lxml"]


def test_a_different_page_is_not_answered_from_the_last_one():
    def page(value):
        return (
            "<a href=\"javascript:showTable('tab12')\">KM Values</a><div id=\"tab12\">"
            f"<div class=\"row\" id=\"tab12r0\"><div class=\"cell\">{value}</div><div class=\"cell\">D-glucose</div>"
            "<div class=\"cell\">Homo sapiens</div><div class=\"cell\">-</div>"
            "<div class=\"cell\">pH 7.5</div><div class=\"cell\">641068</div></div></div>"
        )

    read = [
        [e.km_value for e in brenda_client.parse_brenda_km_html(page(v), "2.7.1.1", ["D-glucose"])]
        for v in ("0.05", "6.0", "0.05")
    ]
    assert read == [[0.05], [6.0], [0.05]]


def test_a_label_is_matched_whole_and_a_dead_link_is_passed_over():
    soup = brenda_client.page_soup(
        "<a href=\"javascript:showTable('tab9')\">Ki Values</a>"
        "<a href=\"javascript:showTable('tab3')\"> Ki Values </a>"
        "<a href=\"#tab4\">KM Values</a><div id=\"tab3\">x</div><div id=\"tab4\">y</div>"
    )
    assert brenda_client._find_table_container(soup, "ki values")["id"] == "tab3"
    assert brenda_client._find_table_container(soup, "KM Values") is None
    assert brenda_client._find_table_container(soup, "Ki") is None
    assert row_form.paper_isoforms("2.7.1.1", "<p>no tables</p>") == {}
