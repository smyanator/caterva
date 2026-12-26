"""The README's 60-second example is the report the command prints.

WHY THIS EXISTS
---------------
On 2026-12-24 the README was rewritten around one example:

    caterva compose "Michaelis-Menten kinetics of human hexokinase on glucose"

followed by lines quoted from the report and the sentence "These lines are
from it, unedited". The brief for that rewrite gave the expected constants as
Km 6.0 mM (BRENDA ref 641068) and kcat 40.1 1/s (ref 739603), which is what
`docs/OWNER_CHECKLIST.md` still said. Running the command against the
committed recording of BRENDA's page returned 6.3 mM and 40.1 1/s, both under
ref 739603: the pick had moved with ADR 0182 and one document had not.

`Tests/test_front_page_example_is_what_the_tool_produces.py` holds the
lactate dehydrogenase block to the resolver. Nothing held this one, and a
quoted report is exactly the text that goes stale without anyone editing it.

WHAT IT CHECKS
--------------
Every line the README quotes under that heading is a line of the report the
real command prints, run in-process against the recorded BRENDA page and the
recorded NCBI, UniProt and PubChem answers. No network: a request with no
recording fails the test.

And the two citation guards, which until that day read only
`Tests/fixtures/*.html`, see the recorded page: the reference is known, it
belongs to EC 2.7.1.1, and a value that is not in a row citing it is caught.
"""
from __future__ import annotations

import importlib.util
import pathlib
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parent.parent
RECORDED = REPO / "Tests" / "fixtures" / "recorded"
README = REPO / "README.md"
HEADING = "## A 60-second example"
SENTENCE = "Michaelis-Menten kinetics of human hexokinase on glucose"


@pytest.fixture()
def report(monkeypatch, capsys):
    """The report for the README's sentence, from recordings only."""
    import httpx

    attempted: list[str] = []

    def refuse(url, *args, **kwargs):
        attempted.append(str(url))
        raise httpx.ConnectError(f"no recording answers {url}; this test does not go live")

    monkeypatch.setattr(httpx, "get", refuse)
    for name in ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY", "https_proxy", "http_proxy", "all_proxy"):
        monkeypatch.setenv(name, "http://127.0.0.1:9")
    monkeypatch.setenv("NO_PROXY", "")
    monkeypatch.setenv("no_proxy", "")
    monkeypatch.setenv("CATERVA_BRENDA_RECORDED", str(RECORDED))
    monkeypatch.setenv("CATERVA_HTTP_RECORDED", str(RECORDED / "http"))
    from caterva.compose.__main__ import main

    code = main([SENTENCE])
    out = capsys.readouterr().out
    assert code == 0
    assert attempted == [], f"a request had no recording and was refused: {attempted}"
    return out


def _section() -> str:
    text = README.read_text(encoding="utf-8")
    assert HEADING in text, f"README.md no longer has the heading {HEADING!r}"
    return text.split(HEADING, 1)[1].split("\n## ", 1)[0]


def _quoted_lines() -> list[str]:
    """Non-empty lines of the section's output blocks (not the command block)."""
    lines: list[str] = []
    blocks = _section().split("```")[1::2]
    for block in blocks:
        language, _, body = block.partition("\n")
        if language.strip() == "bash":
            continue
        lines.extend(line for line in body.splitlines() if line.strip())
    return lines


def test_the_readme_shows_the_command_this_test_runs():
    assert f'caterva compose "{SENTENCE}"' in _section()


def test_the_section_quotes_something():
    """The premise: an empty quotation would make the next test vacuous."""
    lines = _quoted_lines()
    assert len(lines) >= 5, lines
    assert any("reaction_Km" in line for line in lines)
    assert any("reaction_kcat" in line for line in lines)
    assert any(line.startswith("VERDICT:") for line in lines)


def test_every_quoted_line_is_a_line_of_the_report(report):
    printed = set(report.splitlines())
    missing = [line for line in _quoted_lines() if line not in printed]
    assert not missing, (
        "README.md quotes these lines under its 60-second example, and the "
        "command no longer prints them against the recorded BRENDA page:\n  "
        + "\n  ".join(missing)
    )


def _guard(name: str):
    sys.path.insert(0, str(REPO / "scripts"))
    try:
        spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module


def test_the_recorded_page_gives_the_guards_only_linked_references():
    real = _guard("check_documented_citations_are_real")
    pages = real.recorded_enzyme_pages()
    assert "brenda_2.7.1.1.html.gz" in pages, sorted(pages)
    ec, text, linked = pages["brenda_2.7.1.1.html.gz"]
    assert ec == "2.7.1.1"
    assert "739603" in linked and "739603" in real.known_reference_ids()
    # Narrower than "any six digits on the page", which is the point.
    import re

    every_number = set(re.findall(r"\b(\d{6,})\b", text))
    assert linked < every_number, (
        "the recorded page contributes every six-digit number it holds, so "
        "almost any invented reference id would be accepted"
    )
    assert "999999" not in real.known_reference_ids()


def test_a_value_the_cited_rows_do_not_hold_is_caught(tmp_path, monkeypatch):
    """Restore the defect: the right reference beside a number it does not report."""
    match = _guard("check_citations_match_their_enzyme")
    good = "hexokinase\n| `reaction_Km` | 6.3 mM | literature (Homo sapiens) | BRENDA ref 739603 |\n"
    bad = good.replace("6.3 mM", "6.0 mM")
    (tmp_path / "good.md").write_text(good, encoding="utf-8")
    (tmp_path / "bad.md").write_text(bad, encoding="utf-8")
    monkeypatch.setattr(match, "REPO_ROOT", tmp_path)

    monkeypatch.setattr(match, "surfaces", lambda: ("good.md",))
    failures, checked, _ = match.value_mismatches()
    assert checked == 1 and failures == []
    assert match.reference_owners()["739603"] == {"2.7.1.1"}

    monkeypatch.setattr(match, "surfaces", lambda: ("bad.md",))
    failures, checked, _ = match.value_mismatches()
    assert checked == 1 and len(failures) == 1, failures
    assert "6.0" in failures[0] and "739603" in failures[0]
