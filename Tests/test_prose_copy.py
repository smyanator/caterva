"""The editable prose copy must not quietly lose a number.

`paper/manuscript/to_prose.py` makes a second, lesser copy of the manuscript so
that wording can be edited in a word processor and carried back by hand. The
danger is not that it looks worse -- it is meant to -- but that a table comes
out empty or a sentence loses a figure, and the person editing it never sees
what went missing. The first version of that script did exactly this: it wrote
every caption and, because a column spec like `@{}lccccc@{}` defeated its
regex, not one table body under them.

These tests hold the copy to the source: every number the manuscript prints has
to appear in the prose at least as often, bar the typesetting lengths that are
not numbers a reader reads; every table has to arrive with its rows; and no
LaTeX macro may survive into the copy.

They read committed files only and fetch nothing.
"""
import collections
import pathlib
import re
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
MANUSCRIPT = ROOT / "paper" / "manuscript"
TEX = MANUSCRIPT / "main.tex"
PROSE = MANUSCRIPT / "main_prose.md"

#: Lengths in the typesetting, which are not numbers a reader reads: column
#: widths, rule thicknesses, the inter-column gap, an image's width. These are
#: removed from the SOURCE before counting, by the command they belong to
#: rather than by listing the figures, so that a width changing from 6.9cm to
#: 7cm does not need this file edited and a real number never hides behind an
#: exemption.
LENGTHS = (
    re.compile(r"[A-Za-z]\{[\d.]+(?:cm|mm|pt|in|em|ex)\}"),    # P{4.2cm}, p{3.5cm}
    re.compile(r"\\setlength\{[^{}]*\}\{[^{}]*\}"),            # \setlength{\tabcolsep}{3.5pt}
    re.compile(r"(?:width|height|scale)\s*=\s*[\d.]+\s*\\?\w*"),  # width=0.78\linewidth
    re.compile(r"\[[\d.]+(?:cm|mm|pt|in|em|ex)\]"),             # [2pt]
    re.compile(r"\\setcounter\{[^{}]*\}\{[^{}]*\}"),            # \setcounter{table}{0}
)


def without_lengths(text: str) -> str:
    for pattern in LENGTHS:
        text = pattern.sub(" ", text)
    return text


#: A LaTeX comment, but NOT an escaped percent sign. Writing this as `%.*$`
#: deletes the rest of every line that prints a percentage -- "(11.3\% ...
#: interval 6.9--16.3)" loses the interval -- and the numbers then look as
#: though the converter dropped them. It did not; the first version of this
#: test did, and reported four false losses.
COMMENT = re.compile(r"(?m)(?<!\\)%.*$")


def numbers(text: str, *, latex: bool = False) -> collections.Counter:
    """The numbers a text prints, counted.

    `latex` strips LaTeX comments, and must be false for the prose: there a
    bare `%` is a percent sign, and stripping to the end of the line deletes
    the rest of the paragraph. Doing that to the prose made almost every number
    in the paper look lost; doing it to neither hid four real differences
    behind the same mistake on both sides.
    """
    return collections.Counter(re.findall(r"\d+(?:\.\d+)?",
                                          COMMENT.sub("", text) if latex else text))


@pytest.fixture(scope="module")
def prose() -> str:
    if not PROSE.exists():
        pytest.skip("main_prose.md has not been generated")
    return PROSE.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def body() -> str:
    text = TEX.read_text(encoding="utf-8")
    return text[text.index(r"\begin{document}"):]


def test_the_copy_is_in_step_with_the_source(prose: str) -> None:
    """Regenerating must not change it: a stale copy is edited by mistake."""
    before = PROSE.read_text(encoding="utf-8")
    subprocess.run([sys.executable, "to_prose.py"], cwd=MANUSCRIPT, check=True,
                   capture_output=True)
    after = PROSE.read_text(encoding="utf-8")
    PROSE.write_text(before, encoding="utf-8")
    assert after == before, "main_prose.md is stale: re-run paper/manuscript/to_prose.py"


def test_no_number_the_manuscript_prints_is_missing(prose: str, body: str) -> None:
    src, got = numbers(without_lengths(body), latex=True), numbers(prose)
    missing = {n: (c, got.get(n, 0)) for n, c in src.items() if got.get(n, 0) < c}
    assert not missing, f"numbers lost in the prose copy: {missing}"


def test_every_table_arrives_with_its_rows(prose: str, body: str) -> None:
    """A caption with nothing under it is the failure this file was written for."""
    captions = len(re.findall(r"\*\*Table \S+?\*\*", prose))
    assert captions == len(re.findall(r"\\begin\{(?:table|longtable)\}", body))
    for block in re.split(r"(?=\*\*Table )", prose)[1:]:
        head = block.splitlines()[0][:60]
        assert "|---" in block.split("**Figure")[0], f"table with no rows: {head}"


def test_no_latex_macro_survives(prose: str) -> None:
    leftovers = re.findall(r"\\[a-zA-Z]+", prose)
    assert not leftovers, f"LaTeX left in the prose copy: {sorted(set(leftovers))[:8]}"


def test_the_copy_says_it_is_not_the_manuscript(prose: str) -> None:
    """Someone will open this file believing it is the paper. It must say."""
    head = prose[:600]
    assert "main.tex" in head and "to_prose.py" in head
    assert "carried back by hand" in head


def test_citations_read_as_names_and_years(prose: str) -> None:
    """A citation key left in place tells the reader nothing and looks broken."""
    assert not re.search(r"\\cite|citep\{|citet\{", prose)
    assert re.search(r"\(Chang et al\., 2021", prose), "the first citation did not resolve"
