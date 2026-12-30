#!/usr/bin/env python3
"""Descriptive counts made AFTER the scores of the second benchmark were known.

    .venv/bin/python paper/heldout2/posthoc.py

None of these is in PROTOCOL.md. They describe where the errors sit and do not
replace any outcome in summary.json. Annotator A.
"""
import collections
import json

import numpy as np

import benchmark as b

lines = [x for x in b.read_csv(b.HERE / "queries.csv") if x["kind"] == "answerable"]
label = b.load_labels(b.HERE, "A")
row = {(x["query_id"], x["policy"]): x for x in lines}
ids = sorted({x["query_id"] for x in lines})
ec = {x["query_id"]: x["ec"] for x in lines}


#: Nine labels of annotator B, part 1, that contradict the row's own words
#: ("mutant S251A" as isozyme, "pH 4.0, 37 C" as variant): lines written one
#: off. Found by review after scoring. The label files are left as given.
SLIPS = {
    "Ma1b6f6dfff72fc0b": "variant", "Mdc2c1b39335e4990": "variant", "M10ebf26025c42157": "variant",
    "M6b6953c736b5a5e9": "usable", "M16b7ad017a1e1c05": "usable", "M6120eaf7031bedf2": "usable",
    "M7210107fb75bfca3": "usable", "Mb3eb44350600733d": "tagged", "M6ed8a844c732a181": "computed"}


def wrong(i, p, labels=label):
    r = row[i, p]["row_id"]
    return bool(r) and b.is_error(labels[i, r])


def difference(leave_out, p, labels=label):
    keep = [i for i in ids if ec[i] != leave_out]
    enzymes = sorted({ec[i] for i in keep})
    table = np.zeros((len(enzymes), 2))
    for i in keep:
        table[enzymes.index(ec[i])] += (wrong(i, "C", labels) - wrong(i, p, labels), 1)
    draws = np.random.default_rng(b.SEED).integers(0, len(enzymes), (b.DRAWS, len(enzymes)))
    total = table[draws].sum(1)
    return {"queries": len(keep), "C_wrong": sum(wrong(i, "C", labels) for i in keep),
            "other_wrong": sum(wrong(i, p, labels) for i in keep),
            "points": round(100 * table[:, 0].sum() / len(keep), 2),
            "cluster_bootstrap_95": [round(float(x), 2) for x in np.percentile(100 * total[:, 0] / total[:, 1], [2.5, 97.5])]}


def corrected_B(polymorphism=None):
    """Annotator B with SLIPS put right and, if asked, one reading of "variant
    I22/S175" for all ten rows (B split them five and five)."""
    out = {k: dict(v) for k, v in b.load_labels(b.HERE, "B").items()}
    index = {t["id"]: (t["query_id"], t["row_id"]) for t in b.read_csv(b.HERE / "labels" / "task_index.tsv", "\t")}
    for k, status in SLIPS.items():
        out[index[k]]["row_status"] = status
    if polymorphism:
        for (i, r) in out:
            if i.startswith("1.16.1.8:") and label[i, r]["row_status"] == "variant":
                out[i, r]["row_status"] = polymorphism
    return out


errors = [i for i in ids if wrong(i, "C")]
per = collections.Counter(ec[i] for i in errors)
worst, n = per.most_common(1)[0]
out = {
    "status": "post hoc, descriptive, annotator A",
    "enzymes_with_an_error": {p: len({ec[i] for i in ids if wrong(i, p)}) for p in b.POLICIES},
    "C_errors": {
        "all": len(errors), "with_a_disclosing_note": sum(not b.undisclosed(label[i, row[i, "C"]["row_id"]], row[i, "C"]["c_notes"]) for i in errors),
        "only_one_matching_row": sum(row[i, "C"]["matching_rows"] == "1" for i in errors),
        "B5_refused": sum(not row[i, "B5"]["row_id"] for i in errors),
        "B5_wrong_too": sum(wrong(i, "B5") for i in errors),
        "B5_gave_a_row_that_is_not_wrong": sum(bool(row[i, "B5"]["row_id"]) and not wrong(i, "B5") for i in errors),
        "enzyme_with_most": worst, "its_errors": n},
    "without_that_enzyme": {"C_minus_" + p: difference(worst, p) for p in ("B3", "B5")},
    "annotator_B_nine_slips_corrected": {
        name: {"C_minus_" + p: difference(None, p, corrected_B(reading)) for p in ("B3", "B5")}
        for name, reading in (("as given otherwise", None), ("I22/S175 all variant", "variant"),
                              ("I22/S175 all usable", "usable"))},
}
(b.HERE / "posthoc.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
print(json.dumps(out, indent=1))
