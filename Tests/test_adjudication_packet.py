"""The adjudication packet must not leak what it is blinding.

The packet exists because every rate in the paper rests on AI labels that no
biochemist has checked. Its whole value is that the person reading it cannot
tell a row that decides a published score from a control, and cannot see what
the annotator said. A worksheet that carries the tier, the label, or the arm
that returned the row is worse than no packet: it looks like independent
evidence and is not.

These tests hold the packet to that, and to three facts about its contents: the
tiers are disjoint and complete, the rows the registered outcome rests on are
at the front where stopping early cannot lose them, and the third sample's
score-deciding tier is the same 149 rows its own `for_adjudication.py` prints.
They also check that `references.py` only ever reports a PubMed id that is one.

They read committed files only and fetch nothing.
"""
import csv
import importlib.util
import json
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
ADJ = ROOT / "paper" / "adjudication"
PACKET = ADJ / "packet"
SAMPLES = ("sample1", "sample2", "sample3")

#: Columns the worksheet is allowed to carry. Anything else is a leak: these
#: are the row, the query, the paper and the four blanks, and nothing about
#: what any annotator or any arm did with it.
ALLOWED = {"id", "quantity", "ec", "enzyme", "asked_organism", "asked_compound",
           "row_organism", "row_compound", "row_value", "row_commentary",
           "citation", "pubmed_url", "brenda_page",
           "organism_match", "compound_match", "row_status", "note"}

#: The four blanks a person fills in. Named once so that the empty-column test
#: and the rule's "written before any worksheet was filled" test cannot drift.
ANSWER_COLUMNS = ("organism_match", "compound_match", "row_status", "note")

#: Words that would give the game away if they appeared in a worksheet header.
FORBIDDEN = ("tier", "returned_by", "withheld", "A_", "B_", "annotator", "reference_id")


def load(name: str, path: pathlib.Path):
    """Import one of the adjudication scripts by path. They are not a package,
    and the tests must read the same constants the scripts run on rather than a
    copy of them -- that is the whole point of the threshold tests below."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_tsv(path):
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


@pytest.fixture(scope="module")
def report():
    return json.loads((PACKET / "packet.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("sample", SAMPLES)
def test_the_worksheet_carries_no_label_no_arm_and_no_tier(sample: str) -> None:
    """The blinding, which is the only thing making the exercise worth doing."""
    header = read_tsv(PACKET / sample / "worksheet.tsv")[0].keys()
    assert set(header) == ALLOWED, f"{sample}: worksheet columns changed"
    for word in FORBIDDEN:
        assert not any(word in h for h in header), f"{sample}: '{word}' leaked into the worksheet"


@pytest.mark.parametrize("sample", SAMPLES)
def test_the_answer_columns_ship_empty(sample: str) -> None:
    """A packet with answers already in it would be scored as a person's."""
    for row in read_tsv(PACKET / sample / "worksheet.tsv"):
        for field in ANSWER_COLUMNS:
            assert row[field] == "", f"{sample}: {row['id']} ships with {field} filled in"


@pytest.mark.parametrize("sample", SAMPLES)
def test_the_key_covers_the_worksheet_exactly(sample: str) -> None:
    sheet = {r["id"] for r in read_tsv(PACKET / sample / "worksheet.tsv")}
    key = {r["id"] for r in read_tsv(PACKET / sample / "key.tsv")}
    assert sheet == key, f"{sample}: worksheet and key name different rows"


@pytest.mark.parametrize("sample", SAMPLES)
def test_the_tiers_are_disjoint_and_complete(sample: str, report) -> None:
    """Each row is in exactly one tier, so the counts in the README add up."""
    key = read_tsv(PACKET / sample / "key.tsv")
    tiers = [r["tier"] for r in key]
    assert all(tiers), f"{sample}: a row has no tier"
    counts = {t: tiers.count(t) for t in set(tiers)}
    block = next(s for s in report["samples"] if s["sample"] == sample)
    assert counts == {k: v for k, v in block["tiers"].items() if v}
    assert sum(counts.values()) == len(key) == block["rows"]


@pytest.mark.parametrize("sample", SAMPLES)
def test_the_registered_outcome_rows_come_first(sample: str) -> None:
    """A seeded shuffle could bury them; stopping early must not lose them."""
    sheet = read_tsv(PACKET / sample / "worksheet.tsv")
    key = {r["id"]: r for r in read_tsv(PACKET / sample / "key.tsv")}
    critical = {i for i, r in key.items()
                if r["withheld_by_refusal"] == "yes"
                or (r["B_status"] and r["A_status"] != r["B_status"])
                or (r["B_organism"] and r["A_organism"] != r["B_organism"])
                or (r["B_compound"] and r["A_compound"] != r["B_compound"])}
    if not critical:
        pytest.skip(f"{sample} has no withheld rows and no annotator disagreement")
    positions = [n for n, r in enumerate(sheet) if r["id"] in critical]
    assert max(positions) < len(critical), \
        f"{sample}: a row the registered outcome rests on is not in the first {len(critical)}"


@pytest.mark.parametrize("sample", SAMPLES)
def test_a_pubmed_link_is_only_ever_a_real_id(sample: str) -> None:
    """An invented link would send the adjudicator to the wrong paper."""
    for row in read_tsv(PACKET / sample / "worksheet.tsv"):
        url = row["pubmed_url"]
        if not url:
            continue
        assert url.startswith("https://pubmed.ncbi.nlm.nih.gov/")
        assert url.rstrip("/").rsplit("/", 1)[-1].isdigit(), f"{sample}: {url} is not an id"
        assert row["citation"], f"{sample}: {row['id']} has a link but no citation"


@pytest.mark.parametrize("sample", SAMPLES)
def test_a_missing_paper_is_reported_and_not_invented(sample: str) -> None:
    """Where the stored page named no paper, the row must say so."""
    rows = read_tsv(PACKET / sample / "worksheet.tsv")
    blank = [r for r in rows if not r["citation"]]
    text = (PACKET / sample / "rows.md").read_text(encoding="utf-8")
    assert text.count("not in the stored page") == len(blank)
    for row in blank:
        assert row["pubmed_url"] == "", f"{sample}: {row['id']} has a link but no citation"


def test_the_third_sample_tier_one_is_the_published_149() -> None:
    """`for_adjudication.py` prints 149; a packet that disagreed would mean one
    of the two is selecting different rows, and the paper quotes that number."""
    key = read_tsv(PACKET / "sample3" / "key.tsv")
    assert sum(1 for r in key if r["tier"] == "decides a score") == 149
    published = (ROOT / "paper" / "heldout3" / "for_adjudication.md").read_text(encoding="utf-8")
    assert "**149** decide a score" in published


def test_every_sample_draws_rows_that_were_called_usable() -> None:
    """The control tier is the packet's reason for existing; an empty one would
    leave the undeclared-error rate unmeasurable, as it was before."""
    for sample in SAMPLES:
        key = read_tsv(PACKET / sample / "key.tsv")
        usable = [r for r in key if r["tier"] == "labelled usable"]
        assert usable, f"{sample}: no control rows"
        for row in usable:
            assert row["A_status"] == "usable"
            assert row["A_organism"] == "yes" and row["A_compound"] == "same"
            if row["B_status"]:
                assert row["B_status"] == "usable"


def test_the_readme_states_the_counts_the_packet_actually_drew(report) -> None:
    """A README that drifts from the draw misleads about the work's size."""
    text = (ADJ / "README.md").read_text(encoding="utf-8")
    assert f"| **total** | **{report['total_rows']}** |" in text
    for block in report["samples"]:
        row = (f"| `{block['sample']}` | {block['rows']} | "
               f"{block['tiers']['decides a score']} | "
               f"{block['tiers']['labelled usable']} | "
               f"{block['tiers']['annotator A audit']} |")
        assert row in text, f"README row for {block['sample']} does not match the draw"
    missing = sum(s["rows_without_a_citation"] for s in report["samples"])
    assert f"for {missing} rows the paper cannot be named" in text


# --------------------------------------------------------------------------
# The revision rule, and the bands it binds the author to.
#
# REVISION_RULE.md was committed before any human read a row, and it claims that
# score_adjudicated.py prints the band rather than letting the author choose it,
# and that this file holds the two together. These tests are what make that
# claim true: edit a threshold in the document alone, or in the script alone,
# and they fail.
# --------------------------------------------------------------------------
RULE = PACKET.parent / "REVISION_RULE.md"


def band_table() -> dict:
    """The bands as the document states them: name -> upper bound, as a percent."""
    found = {}
    for line in RULE.read_text(encoding="utf-8").splitlines():
        # | **A** | < 5% | ... |   and   | **B** | 5-15% | ... |
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else []
        if len(cells) < 3:
            continue
        name = cells[0].strip("* ")
        if name not in ("A", "B", "C", "D"):
            continue
        # "< 5%" and "5-15%" name an upper bound; "> 30%" is the open end and
        # names none. Reading the last number in every cell made band D's upper
        # bound 30, the same as C's, and the rising-thresholds test caught it.
        numbers = re.findall(r"(\d+)%", cells[1])
        found[name] = None if cells[1].lstrip().startswith(">") or not numbers else int(numbers[-1])
    return found


def test_the_rule_states_four_bands_with_rising_thresholds():
    bands = band_table()
    assert list(bands) == ["A", "B", "C", "D"], f"bands in the document: {bands}"
    assert bands["A"] == 5 and bands["B"] == 15 and bands["C"] == 30
    assert bands["D"] is None, "band D is the open end and names no upper bound"


def test_the_script_and_the_document_agree_on_every_threshold():
    """The mechanical half of the rule 'no threshold moves after the fact'."""
    scorer = load("score_adjudicated", PACKET.parent / "score_adjudicated.py")
    document = band_table()
    script = {name: upper for upper, name, _ in scorer.BANDS}
    assert set(document) == set(script) == {"A", "B", "C", "D"}, (
        f"document: {sorted(document)}, script: {sorted(script)}")
    # Compared as one mapping rather than branch by branch: with the comparison
    # inside an if/else, a document that parsed to nothing passed the test
    # without checking anything, which the vacuous-test guard caught.
    as_fractions = {name: (None if upper is None else upper / 100) for name, upper in document.items()}
    open_ended = {name for name, upper in as_fractions.items() if upper is None}
    assert open_ended == {"D"}, f"exactly band D is open-ended; got {open_ended}"
    assert all(abs(script[n] - as_fractions[n]) < 1e-9 for n in as_fractions if n not in open_ended), (
        f"the document says {document} and the script says "
        f"{ {n: round(u * 100, 2) for n, u in script.items()} }")
    assert script["D"] > 1.0, "band D must swallow every rate up to 100%"


def test_a_rate_on_a_boundary_takes_the_worse_band():
    """The rule says there is no rounding toward the band the author prefers."""
    scorer = load("score_adjudicated", PACKET.parent / "score_adjudicated.py")
    assert scorer.band(0.0499)[0] == "A"
    assert scorer.band(0.05)[0] == "B", "5.0% exactly is band B, not A"
    assert scorer.band(0.15)[0] == "C", "15.0% exactly is band C, not B"
    assert scorer.band(0.30)[0] == "D", "30.0% exactly is band D, not C"
    assert scorer.band(1.0)[0] == "D"


def test_the_rule_was_written_before_any_worksheet_was_filled():
    """A rule written after the disagreement rate is known is not a rule. The
    packet ships with empty answer columns, so this holds as long as nobody has
    committed a filled worksheet; it fails the moment one is committed without
    the rule being older than it."""
    assert RULE.exists(), "the revision rule must exist before adjudication starts"
    for sample in SAMPLES:
        sheet = read_tsv(PACKET / sample / "worksheet.tsv")
        # Pin the source before filtering it: without this the test passed just
        # as happily on an empty worksheet, which is the one case it exists to
        # rule out. The vacuous-test guard caught that.
        assert sheet, f"{sample}: the worksheet is empty, so it proves nothing about answers"
        assert set(ANSWER_COLUMNS) <= set(sheet[0]), f"{sample}: worksheet has no answer columns to check"
        filled = [r for r in sheet if any((r.get(c) or "").strip() for c in ANSWER_COLUMNS)]
        assert not filled, (
            f"{sample}: {len(filled)} worksheet rows carry answers. Adjudication has "
            "started, so check that REVISION_RULE.md predates them in git history.")


def test_the_rule_names_what_it_forbids_the_author_to_do():
    """Thresholds without the procedural rules are a table, not a commitment."""
    text = RULE.read_text(encoding="utf-8").lower()
    for phrase in ("no threshold moves after the fact",
                   "no dropping the control tier",
                   "no re-adjudication of a row because its verdict was inconvenient"):
        assert phrase in text, f"the rule no longer states: {phrase}"
    assert "band d is a real possibility" in text, (
        "the rule must say plainly that withdrawing the rates is a possible outcome")
