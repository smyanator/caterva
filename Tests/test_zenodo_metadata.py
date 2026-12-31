"""The Zenodo record's metadata must not say more than the paper does.

A Zenodo record is minted once and then cited; a reader who follows the DOI
reads this metadata before they read the manuscript. So the claims here are
held to the same standard as the ones in main.tex, and for the same reason the
model-provenance test exists: the failure mode is not a lie, it is a figure or
a caveat that was true when written and quietly stopped being true.
"""
import json
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def record():
    path = ROOT / ".zenodo.json"
    assert path.exists(), ".zenodo.json is missing; Zenodo would guess the metadata instead"
    return json.loads(path.read_text())


def test_it_parses_and_carries_the_fields_zenodo_reads(record):
    for field in ("title", "upload_type", "description", "license", "creators", "keywords"):
        assert record.get(field), f"{field} is missing or empty, so Zenodo falls back to a guess"
    assert record["license"] == "Apache-2.0", "licence disagrees with LICENSE and CITATION.cff"


def test_no_orcid_is_invented(record):
    """The author has no ORCID. An empty or invented one is worse than none.

    Mirrors test_model_provenance: a field nobody can fill must stay absent
    rather than be filled with something plausible.
    """
    blob = json.dumps(record).lower()
    assert "orcid" not in blob, (
        "an ORCID appears in .zenodo.json; the author has none, so this was invented "
        "or left as a placeholder. Remove it, or add the real one once registered.")


def test_the_keywords_are_the_manuscript_s_keywords(record):
    """Drift here is silent: the record is read by machines that index on keywords."""
    tex = (ROOT / "paper/manuscript/main.tex").read_text()
    match = re.search(r"\\textbf\{Keywords:\}(.*?)\\end\{abstract\}", tex, re.S)
    assert match, "no keyword block found in main.tex, so this test proves nothing"
    printed = {
        k.strip().lower()
        for k in re.sub(r"\\\\|\n", " ", match.group(1)).split(";")
        if k.strip()
    }
    assert printed, "the manuscript's keyword list parsed as empty"
    recorded = {k.lower() for k in record["keywords"]}
    missing = printed - recorded
    assert not missing, f"the manuscript lists keywords the Zenodo record omits: {sorted(missing)}"


def test_the_description_admits_the_labels_are_unadjudicated(record):
    """While adjudication is open, the record must say so.

    Someone who follows the DOI and reuses the labels without reading the
    manuscript is the person this sentence is for. The guard releases only
    when the submission checklist marks adjudication done.
    """
    guide = (ROOT / "paper/manuscript/SUBMISSION_GUIDE.md").read_text()
    assert "1.1" in guide, "the checklist item is not in the guide, so this test proves nothing"
    # Match the item, not its prefix, exactly as test_model_provenance does.
    adjudicated = bool(re.search(r"-\s*\[[xX]\]\s*1\.1(?![0-9a-zA-Z])", guide))
    description = record["description"].lower()
    assert description, "the description is empty, so the checks below would prove nothing"
    # Written as `done or caveat present` rather than under an `if`: an assertion
    # inside a branch stops checking anything the moment the branch is skipped,
    # which the vacuous-test guard caught here on the first attempt.
    said = "not been adjudicated" in description or "unadjudicated" in description
    assert adjudicated or said, (
        "adjudication is still open (item 1.1 unticked) but the Zenodo description "
        "does not say the labels are unadjudicated")
    assert adjudicated or "lower bound" in description, (
        "the description omits that the rates are lower bounds, which the abstract states")


def test_the_description_does_not_promise_a_paper_doi_that_does_not_exist(record):
    """A related identifier pointing at a DOI that resolves to nothing is worse than none."""
    rels = record.get("related_identifiers", [])
    assert rels, "no related identifiers at all, so this test would check nothing"
    dois = [r.get("identifier", "") for r in rels
            if r.get("identifier", "").startswith("10.") or "doi.org" in r.get("identifier", "")]
    self_cites = [d for d in dois if "zenodo" in d.lower()]
    assert not self_cites, (
        f"the record cites a Zenodo DOI that does not exist until it is minted: {self_cites}")
