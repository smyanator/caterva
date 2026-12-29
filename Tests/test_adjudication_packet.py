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
import json
import pathlib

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

#: Words that would give the game away if they appeared in a worksheet header.
FORBIDDEN = ("tier", "returned_by", "withheld", "A_", "B_", "annotator", "reference_id")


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
        for field in ("organism_match", "compound_match", "row_status", "note"):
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
