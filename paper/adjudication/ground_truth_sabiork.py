"""Score the benchmark's AI labels against SABIO-RK's hand-curated enzyme form.

WHAT THIS REPLACES, AND WHAT IT DOES NOT.  The protocol asks a biochemist to
read the primary papers and say, row by row, whether BRENDA's value describes
the natural unmodified enzyme.  This file answers a narrower question that does
not need a biochemist, because somebody else has already answered it: where
SABIO-RK curated the same primary paper, its curators recorded the form of the
enzyme as a field.  Two curation teams read one paper; this compares them.

It is a weaker instrument than the adjudication in three ways, each of which is
reported rather than hidden:

1. It only reaches papers SABIO-RK also curated, which is a minority.
2. It speaks about a paper, not about a BRENDA row.  Where a paper reports both
   a wild type and a mutant, SABIO-RK holding both settles nothing about which
   one BRENDA's row took, so the row is recorded INDETERMINATE and is excluded
   from the rate.  Dropping it would quietly pick the easy rows.
3. SABIO-RK can be wrong.  A disagreement is a disagreement between two hand
   curations, not proof that this paper's label is the wrong one.  That is why
   the output is a disagreement rate d and not an error rate.

What it is good for is the direction the author cannot talk himself out of: a
row SABIO-RK records as a mutant or a tagged construct, which this paper's
labels called usable, is an undeclared error by an independent hand reading.

The fields used are enzyme_description.wildtype ("Wildtype" or "Mutant"),
enzyme_description.mutant_spec (free text that also names tags and isoenzymes)
and enzyme_description.is_recombinant.  is_recombinant is NOT read as a defect:
most modern kinetics is done on recombinant protein and BRENDA's own rows are
not marked for it, so reading it as one would manufacture disagreement.

SABIO-RK is licensed for non-commercial academic use and asks to be cited; see
fetch_sabiork.py, which also explains why no SABIO-RK record is stored here.
"""

from __future__ import annotations

import csv
import json
import pathlib
import re
import sys
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
PACKET = HERE / "packet"
CACHE = HERE / "sabiork_cache"
SAMPLES = ("sample1", "sample2", "sample3")

#: A substitution code: one residue letter, a position, another residue letter.
#: Written to need the position, so that a bare "PS1" or "AspRS2" is not read as
#: a mutation.  Three-letter forms (Asp236Asn) are matched too.
ONE = "ACDEFGHIKLMNPQRSTVWY"
THREE = "Ala|Arg|Asn|Asp|Cys|Gln|Glu|Gly|His|Ile|Leu|Lys|Met|Phe|Pro|Ser|Thr|Trp|Tyr|Val"
SUBSTITUTION = re.compile(
    rf"(?:\b[{ONE}]\d{{1,4}}[{ONE}]\b)|(?:\b(?:{THREE})\d{{1,4}}(?:{THREE})\b)", re.IGNORECASE
)
#: Deletion and truncation notations, which are modifications but not
#: substitutions.
TRUNCATION = re.compile(r"\b(?:delta|Δ|del|trunc\w*)\b|\bdeletion\b", re.IGNORECASE)
#: Affinity tags and fusion partners.  "tag" alone catches His-tag, His6-tagged,
#: N-terminal His-tag and the rest without listing every spelling.
TAG = re.compile(r"\btag|fusion|\bGST\b|\bMBP\b|\bFLAG\b|thioredoxin|intein|\bSUMO\b", re.IGNORECASE)
#: An isoenzyme or isoform name.  These are different gene products, not
#: modifications of one, and this paper treats them as neither wrong nor usable.
ISOZYME = re.compile(r"iso(?:enzyme|zyme|form)|\bclass\s+[IVX]+\b", re.IGNORECASE)


def form(description: dict) -> str:
    """What SABIO-RK records about the form of the enzyme, as one word.

    Order matters.  A "R18A His-tagged" entry is both a mutant and tagged, and
    the mutation is the graver finding, so mutant is tested first.  Reading the
    tag first would have filed four such entries as merely tagged.
    """
    spec = (description.get("mutant_spec") or "").strip()
    if (description.get("wildtype") or "").lower() == "mutant":
        return "mutant"
    if SUBSTITUTION.search(spec) or TRUNCATION.search(spec):
        return "mutant"
    if TAG.search(spec):
        return "tagged"
    if ISOZYME.search(spec):
        return "isozyme"
    if spec and spec.lower() not in ("none", "-", "wildtype", "wild-type", "wild type"):
        return "other-spec"
    return "wildtype"


#: How this paper's own row_status maps onto the same three-way question.
#: "unsure" and the isozyme statuses are neither wrong nor usable in the
#: paper's scoring, so they cannot disagree with anything and are excluded.
CLEAN = {"usable"}
DIRTY = {"variant", "tagged", "allele"}
#: "altered" is about the assay or the preparation, not the protein.
#: SABIO-RK's enzyme-form fields say nothing about it, so this instrument
#: cannot adjudicate it: counting it as DIRTY made one row disagree purely
#: because the ground truth is silent. Reported in its own stratum instead.
OUT_OF_SCOPE = {"altered"}


def verdict_for(entries: list, ec: str, organism: str) -> tuple:
    """SABIO-RK's verdict on one benchmark row, and why.

    Narrows the paper's entries to the row's EC number and then, if that leaves
    anything, to the row's organism.  Narrowing to the organism only when it
    does not empty the set keeps rows whose organism BRENDA and SABIO-RK spell
    differently, instead of silently calling them indeterminate.
    """
    ec = (ec or "").strip()
    same_ec = [e for e in entries if (e["enzyme_description"].get("ec_number") or "").strip() == ec]
    if not same_ec:
        return "no-entry", "SABIO-RK curated this paper but not this EC number", 0
    organism = (organism or "").strip().lower()
    same_organism = [
        e for e in same_ec
        if ((e["general"].get("organism") or {}).get("name") or "").strip().lower() == organism
    ]
    pool = same_organism or same_ec
    scope = "EC and organism" if same_organism else "EC only"
    forms = {form(e["enzyme_description"]) for e in pool}
    if forms == {"wildtype"}:
        return "wildtype", f"every SABIO-RK entry for this paper ({scope}) is an untagged wild type", len(pool)
    if forms and not (forms & {"wildtype", "isozyme", "other-spec"}):
        return "modified", f"every SABIO-RK entry for this paper ({scope}) is {'/'.join(sorted(forms))}", len(pool)
    return "mixed", f"SABIO-RK holds {'/'.join(sorted(forms))} for this paper ({scope})", len(pool)


#: Where each sample's AI labels live, relative to paper/.
LABEL_DIRS = {"sample1": "heldout", "sample2": "heldout2", "sample3": "heldout3"}


def ai_labels(sample: str, run: str = "annotator_A") -> dict:
    """The AI labels for one sample, keyed by row id.

    The adjudication worksheets carry the row, the query and the citation but
    NO label: they are blinded on purpose, and a test asserts they stay that
    way. So the labels have to come from the annotator directories and be
    joined back on the id, which the worksheet and the label files share.
    Reading row_status off the worksheet gave 46 blanks and zero comparable
    rows, which is how this was found.
    """
    out = {}
    directory = PACKET.parent.parent / LABEL_DIRS[sample] / "labels" / run
    for tsv in sorted(directory.glob("*.tsv")):
        with open(tsv) as handle:
            for row in csv.DictReader(handle, delimiter="\t"):
                if row.get("id"):
                    out[row["id"]] = row
    return out


def rows() -> list:
    """Every adjudication-packet row, with its AI label joined back on."""
    out = []
    for sample in SAMPLES:
        labels = ai_labels(sample)
        with open(PACKET / sample / "worksheet.tsv") as handle:
            sheet = list(csv.DictReader(handle, delimiter="\t"))
        missing = [r["id"] for r in sheet if r["id"] not in labels]
        if missing:
            raise SystemExit(f"{sample}: {len(missing)} packet rows have no label, e.g. {missing[:3]}")
        for row in sheet:
            row["sample"] = sample
            # The worksheet's own answer columns are blank by design; take the
            # label from the annotator run and say so in the field name.
            row["row_status"] = labels[row["id"]].get("row_status")
            out.append(row)
    return out


def main() -> int:
    if not CACHE.exists():
        print("No SABIO-RK cache. Run fetch_sabiork.py first.", file=sys.stderr)
        return 2
    held = {p.stem: json.loads(p.read_text())["entries"] for p in CACHE.glob("*.json")}
    key = json.loads((PACKET / "key.json").read_text()) if (PACKET / "key.json").exists() else {}

    counts = Counter()
    compared, disagreements = [], []
    for row in rows():
        match = re.search(r"(\d{4,9})", row.get("pubmed_url") or "")
        if not match:
            counts["no citation"] += 1
            continue
        entries = held.get(match.group(1))
        if entries is None:
            counts["paper not fetched"] += 1
            continue
        if not entries:
            counts["paper not in SABIO-RK"] += 1
            continue
        verdict, why, n = verdict_for(entries, row.get("ec"), row.get("row_organism"))
        if verdict in ("no-entry", "mixed"):
            counts[f"indeterminate: {verdict}"] += 1
            continue
        status = (row.get("row_status") or "").strip().lower()
        if status in OUT_OF_SCOPE:
            counts["out of scope for this instrument (altered assay or preparation)"] += 1
            continue
        if status in CLEAN:
            label = "clean"
        elif status in DIRTY:
            label = "dirty"
        else:
            counts[f"label neither clean nor dirty ({status or 'blank'})"] += 1
            continue
        ground = "clean" if verdict == "wildtype" else "dirty"
        agree = label == ground
        counts["compared"] += 1
        counts["agree" if agree else "disagree"] += 1
        record = {
            "id": row["id"], "sample": row["sample"], "pubmed_id": match.group(1),
            "label": label, "row_status": status, "sabiork": ground, "why": why,
            "sabiork_entries": n, "tier": (key.get(row["id"]) or {}).get("tier"),
        }
        compared.append(record)
        if not agree:
            disagreements.append(record)
            counts["undeclared error (label clean, SABIO-RK modified)" if label == "clean"
                   else "declared error SABIO-RK calls clean"] += 1

    total = counts["compared"]
    d = counts["disagree"] / total if total else None
    plus = counts["undeclared error (label clean, SABIO-RK modified)"]
    # Rows are not independent: several rows of one benchmark come from one
    # paper, and one paper gives one SABIO-RK verdict, so a single tagged
    # paper can contribute four disagreeing rows. The paper-level count is the
    # conservative denominator and is reported beside the row-level one rather
    # than instead of it.
    papers = {r["pubmed_id"] for r in compared}
    papers_disagreeing = {r["pubmed_id"] for r in disagreements}
    papers_undeclared = {r["pubmed_id"] for r in disagreements if r["label"] == "clean"}
    report = {
        "source": "SABIO-RK, hand-curated enzyme form, via its JSON export endpoint",
        "licence": "SABIO-RK: non-commercial academic use, citation required. No record redistributed.",
        "papers_in_cache": len(held),
        "papers_also_in_sabiork": sum(1 for v in held.values() if v),
        "counts": dict(counts),
        "compared": total,
        "disagreements": counts["disagree"],
        "d": d,
        "d_plus": plus / total if total else None,
        "d_plus_count": plus,
        "papers_compared": len(papers),
        "papers_disagreeing": len(papers_disagreeing),
        "papers_undeclared": len(papers_undeclared),
        "d_by_paper": len(papers_disagreeing) / len(papers) if papers else None,
        "rows": compared,
    }
    out = HERE.parent / "results" / "ground_truth_sabiork.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=1))

    print(f"papers fetched: {len(held)}; curated by SABIO-RK too: {report['papers_also_in_sabiork']}")
    for k, v in sorted(counts.items(), key=lambda kv: -kv[1]):
        print(f"  {v:5}  {k}")
    if total:
        print(f"\ncomparable rows: {total}")
        print(f"disagreements:   {counts['disagree']}  (d = {d:.1%})")
        print(f"of which undeclared (label said usable, SABIO-RK says modified): {plus}")
        print(f"by paper:        {len(papers_disagreeing)} of {len(papers)} "
              f"({report['d_by_paper']:.1%}); {len(papers_undeclared)} of them undeclared")
        try:
            sys.path.insert(0, str(HERE))
            from score_adjudicated import band  # noqa: E402
            name, action = band(d)
            by_paper, _ = band(report["d_by_paper"])
            print(f"\nREVISION RULE band, by row:   {name} --- {action}")
            print(f"REVISION RULE band, by paper: {by_paper}")
            print("This is a cross-curation disagreement rate on a small overlap, not the")
            print("adjudication's d. The rule's bands are stated for it as a yardstick only.")
        except Exception as error:  # pragma: no cover - reported, not swallowed
            print(f"(could not read the revision rule's bands: {error})")
    print(f"\nwritten: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
