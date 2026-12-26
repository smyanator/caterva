#!/usr/bin/env python3
"""Development-set benchmark of kinetic-constant retrieval from saved BRENDA pages.

Fully offline and deterministic. Run from anywhere:

    .venv/bin/python paper/benchmark/run_devset.py

Outputs (paper/results/):

    devset_rows.csv       every parsed row with its classifier labels
    devset_queries.csv    one line per query: what B1, B2 and C returned, scored
    devset_isoform.csv    the labelled-set check (human hexokinase, D-glucose, Km)
    devset_summary.json   counts, denominators, Wilson 95% intervals
    devset_summary.md     the same as tables

READ paper/benchmark/README.md BEFORE QUOTING A NUMBER FROM THIS. It is a
development set: the guards under test were debugged on these very pages, and
the row labels come from the tool's own classifiers.

PAGES
-----
Every `Tests/fixtures/brenda_*.html` and
`Tests/fixtures/recorded/brenda_<EC>.html.gz` (an enzyme page; the
`brenda_reference_*` literature pages hold no kinetic table and are not read).
The glob is the rule: no page is added or left out by hand. A page's EC is the
EC number most often printed on it; the two synthetic layout fixtures that
print none are given the EC their own test passes
(`Tests/test_table_scoping.py`: 1.1.1.27).

(a) ROWS
--------
For each page and each quantity (Km: "KM Values", kcat: "Turnover Numbers",
Ki: "Ki Values"), every row Caterva's parser yields:

    brenda_client.parse_brenda_km_html(html, ec, target_substrates=[],
        target_organism=None, fallback_uniprot=None,
        require_substrate_match=False, table_label=<the table>)

i.e. any organism, any compound. The parser itself drops rows whose organism
cell is not binomial-shaped, BRENDA's "N entries" summary rows, and a range
row beside a single-value row of the same compound and organism; the summary
reports how many numeric rows of each table container it did not yield.

(b) ROW LABELS (the functions used, and nothing else)
-----------------------------------------------------
    flagged            BRENDAKmEntry.flagged, set by parse_brenda_km_html
                       (implausible value, a Km row mentioning kcat, or a row
                       not inside the named table)
    predicted          row_form.predicted(commentary)
    variant            protein_variant.classify(commentary).status == "variant"
                       with .kind "mutant" or "isozyme"
    altered prep.      enzyme_preparation.classify(commentary)
                       .differs_for(quantity)  (immobilised / tagged /
                       covalently modified, unless the commentary says the
                       quantity was not altered)
    construct          row_form.construct_of(commentary) is not None
                       (isolated domain, chimera, fusion, cosolvent ...)
    usable             none of the above (protein_variant status wild_type,
                       unstated or absent)

A row's one-word class is the first of those that applies, in that order.
"Other organism" and "other compound" are not properties of a row; they are
relations between a row and a query and are scored per query (e) with
brenda_client.organism_matches and brenda_client.substrate_matches.

(c) QUERIES (enumeration rule; nothing is hand-picked)
------------------------------------------------------
One query for every distinct (page, EC, organism, compound, quantity) such
that the parser yields at least one row of that quantity's table on that page
with that organism cell and that compound name, both taken verbatim from the
row. Rows with no compound cell (the parser's best-effort label is then the
commentary or "unknown compound") define no query, because there is no
compound name to ask for; they remain on the page and are counted.

(d) POLICIES
------------
B1  naive first-hit: the first row of the table, in the order the parser
    yields rows, whose compound name contains the query compound as a
    case-insensitive substring. Any organism. No screening.
B2  filtered first-hit: the first row whose organism equals the query
    organism and whose compound name equals the query compound (both
    case-insensitive, whitespace-normalised). No variant or preparation
    screening. By construction B2 always answers and is never wrong on
    organism or compound.
C   Caterva: fallback_logic.resolve_kinetic_value(ec, organism, compound,
    quantity=q, html_provider=<the saved page>, uniprot_provider -> None,
    taxon_id_provider -> None, search_literature=False), every other argument
    at its default (no cross-species, no variants). That is exactly how
    scripts/report_lab.py drives the resolver for `cite.py --fixture`. The row
    it carried is captured by wrapping fallback_logic.citation_from_brenda_entry
    (called once with the chosen row); behaviour is not changed.

Network: the resolver also asks NCBI Taxonomy (source_context) and PubChem
(buffer_identity) about words in the commentary, through http_retry.retry_get.
Here every such request is refused before a socket opens
(http_retry._live_get raises httpx.ConnectError; socket.connect is blocked as
a backstop; the retry back-off sleep is skipped) and counted per query.
`--http-recorded DIR` answers the requests that have a committed recording
(Tests/fixtures/recorded/http) and refuses the rest.

(e) SCORING
-----------
The row a policy returned is labelled against the query:
    wrong_organism   not organism_matches(row.organism, query.organism)
    wrong_compound   not substrate_matches(row.compound, query.compound)
                     (a substring hit on a different compound)
    variant_mutant / variant_isozyme / altered_prep / construct / predicted /
    flagged          the row labels of (b)
primary error = wrong_organism or wrong_compound or variant (either kind) or
altered_prep; any error = primary or construct or predicted or flagged; clean
= no error. A query "has a usable row" when some row of its organism
(organism_matches) and compound (substrate_matches) is class "usable". A
refusal on such a query is lost coverage; a refusal on a query with no usable
row is a correct refusal.

Proportions are given as k/n with a Wilson 95% score interval, never alone.
"""
from __future__ import annotations

import argparse
import collections
import csv
import glob
import gzip
import hashlib
import json
import math
import os
import re
import socket
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TESTS = ROOT / "Tests"
RESULTS = ROOT / "paper" / "results"

QUANTITIES = ("km", "kcat", "ki")
NO_EC_FALLBACK = "1.1.1.27"  # Tests/test_table_scoping.py
LABELLED_TSV = TESTS / "fixtures" / "labelled" / "ec_2.7.1.1_homo_sapiens_glucose_km_isozymes.tsv"
LABELLED_PAGE = "Tests/fixtures/recorded/brenda_2.7.1.1.html.gz"
ISOFORMS_ASKED = ("hexokinase I", "hexokinase II", "hexokinase III", "glucokinase")

PRIMARY = ("wrong_organism", "wrong_compound", "variant_mutant", "variant_isozyme", "altered_prep")
SECONDARY = ("construct", "predicted", "flagged")

# ----------------------------------------------------------------- offline ---

BLOCKED: list[str] = []  # hosts of refused requests, in order


def go_offline(http_recorded: str | None) -> None:
    """Refuse every network request, before any Caterva module is imported."""
    os.environ.pop("CATERVA_HTTP_RECORD", None)
    os.environ.pop("CATERVA_BRENDA_RECORDED", None)
    if http_recorded:
        os.environ["CATERVA_HTTP_RECORDED"] = str(Path(http_recorded).resolve())
    else:
        os.environ.pop("CATERVA_HTTP_RECORDED", None)
    for name in ("NCBI_API_KEY", "CORE_API_KEY", "CATERVA_ENABLE_KEGG"):
        os.environ.pop(name, None)

    def refuse_connect(self, address, *args, **kwargs):
        BLOCKED.append(f"socket:{address!r}")
        raise OSError("network disabled by paper/benchmark/run_devset.py")

    socket.socket.connect = refuse_connect  # type: ignore[method-assign]
    socket.socket.connect_ex = refuse_connect  # type: ignore[method-assign]

    sys.path.insert(0, str(TESTS))
    sys.path.insert(0, str(ROOT))
    import httpx
    import http_retry

    def refused(url, kwargs):
        host = re.sub(r"^https?://([^/]+).*$", r"\1", str(url))
        BLOCKED.append(host)
        raise httpx.ConnectError("network disabled by paper/benchmark/run_devset.py")

    http_retry._live_get = refused
    # retry_get sleeps 1 s, 2 s, 4 s between attempts at a refused connection.
    http_retry.time = types.SimpleNamespace(sleep=lambda seconds: None)


# ------------------------------------------------------------------- pages ---

def page_paths() -> list[str]:
    plain = sorted(glob.glob(str(TESTS / "fixtures" / "brenda_*.html")))
    recorded = sorted(
        p for p in glob.glob(str(TESTS / "fixtures" / "recorded" / "brenda_*.html.gz"))
        if not Path(p).name.startswith("brenda_reference_")
    )
    return [str(Path(p).relative_to(ROOT)) for p in plain + recorded]


def read_page(rel: str) -> str:
    path = ROOT / rel
    if rel.endswith(".gz"):
        with gzip.open(path, "rt", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    return path.read_text(encoding="utf-8", errors="replace")


def page_ec(html: str) -> tuple[str, bool]:
    found = collections.Counter(re.findall(r"\b\d+\.\d+\.\d+\.\d+\b", html))
    if not found:
        return NO_EC_FALLBACK, False
    top = sorted(found.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
    return top, True


# ------------------------------------------------------------------ labels ---

def norm(text) -> str:
    return " ".join(str(text or "").split()).lower()


def has_compound_name(entry) -> bool:
    label = entry.substrate or ""
    if label == "unknown compound":
        return False
    return norm(label) != norm(entry.conditions) or not entry.conditions


def row_labels(entry, quantity: str) -> dict:
    import enzyme_preparation
    import protein_variant
    import row_form

    variant = protein_variant.classify(entry.conditions)
    prep = enzyme_preparation.classify(entry.conditions)
    out = {
        "flagged": bool(entry.flagged),
        "predicted": bool(row_form.predicted(entry.conditions)),
        "variant_mutant": variant.status == "variant" and variant.kind == "mutant",
        "variant_isozyme": variant.status == "variant" and variant.kind == "isozyme",
        "altered_prep": bool(prep.differs_for(quantity)),
        "construct": row_form.construct_of(entry.conditions) is not None,
    }
    out["variant_status"] = variant.status
    out["preparation_status"] = prep.status
    for name in ("flagged", "predicted", "variant_mutant", "variant_isozyme", "altered_prep", "construct"):
        if out[name]:
            out["row_class"] = name
            break
    else:
        out["row_class"] = "usable"
    return out


def score(entry, quantity: str, organism: str, compound: str) -> dict:
    """Labels of a returned row against the query that returned it."""
    import brenda_client as bc

    labels = row_labels(entry, quantity)
    labels["wrong_organism"] = not bc.organism_matches(entry.organism or "", organism)
    labels["wrong_compound"] = not bc.substrate_matches(entry.substrate or "", compound)
    labels["primary_error"] = any(labels[k] for k in PRIMARY)
    labels["any_error"] = labels["primary_error"] or any(labels[k] for k in SECONDARY)
    return labels


def wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float] | None:
    if n == 0:
        return None
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def frac(k: int, n: int) -> dict:
    ci = wilson(k, n)
    return {
        "k": k, "n": n,
        "wilson95": None if ci is None else [round(ci[0], 4), round(ci[1], 4)],
    }


def show(f: dict) -> str:
    if f["n"] == 0:
        return f"{f['k']}/0"
    lo, hi = f["wilson95"]
    return f"{f['k']}/{f['n']} ({100 * lo:.1f}-{100 * hi:.1f}%)"


# ----------------------------------------------------------------- workers ---

PAGES: dict[str, dict] = {}   # rel -> {"html", "ec", "ec_printed", "sha256"}
ROWS: dict[tuple, list] = {}  # (rel, quantity) -> entries


def load_everything() -> None:
    import brenda_client as bc
    import fallback_logic as fl

    for rel in page_paths():
        html = read_page(rel)
        ec, printed = page_ec(html)
        PAGES[rel] = {
            "html": html, "ec": ec, "ec_printed": printed,
            "sha256": hashlib.sha256(html.encode("utf-8", errors="replace")).hexdigest(),
        }
        for q in QUANTITIES:
            ROWS[(rel, q)] = bc.parse_brenda_km_html(
                html, ec, target_substrates=[], target_organism=None,
                fallback_uniprot=None, require_substrate_match=False,
                table_label=fl.QUANTITY_TABLE_LABELS[q],
            )


def raw_numeric_rows(html: str, label: str) -> int | None:
    """Rows of the named table container whose first cell is a number or a
    range and that are not BRENDA's 'N entries' summary rows: counted
    without the parser's organism and range rules, to say what it dropped.
    None when the page has no such container."""
    import brenda_client as bc
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "lxml")
    container = bc._find_table_container(soup, label)
    if container is None:
        return None
    seen: dict = {}
    for row in container.find_all("div", class_=re.compile(r"row")) + container.find_all(
            "div", id=re.compile(r"sr\d+$")):
        seen.setdefault(id(row), row)
    count = 0
    for row in seen.values():
        cells = [c.get_text(strip=True) for c in row.find_all("div", class_="cell")]
        if len(cells) < 3:
            continue
        first = cells[0].strip()
        if not (re.match(r"^\d+\.?\d*$", first) or bc._RANGE_VALUE.match(first)):
            continue
        if bc._AGGREGATE_ROW.search(" | ".join(cells)):
            continue
        count += 1
    return count


def resolve(rel: str, organism: str, compound: str, quantity: str, **extra) -> dict:
    """Policy C for one query: the resolver's own answer or refusal."""
    import fallback_logic as fl

    page = PAGES[rel]
    captured: list = []
    original = fl.citation_from_brenda_entry

    def capture(entry):
        captured.append(entry)
        return original(entry)

    before = len(BLOCKED)
    fl.citation_from_brenda_entry = capture
    try:
        result = fl.resolve_kinetic_value(
            page["ec"], organism, compound,
            html_provider=lambda ec_number, timeout=15: page["html"],
            uniprot_provider=lambda *a, **k: None,
            taxon_id_provider=lambda *a, **k: None,
            search_literature=False,
            quantity=quantity,
            **extra,
        )
    except Exception as exc:  # noqa: BLE001 - recorded, never hidden
        return {"status": "exception", "reason": f"{type(exc).__name__}: {exc}",
                "blocked": BLOCKED[before:]}
    finally:
        fl.citation_from_brenda_entry = original
    blocked = BLOCKED[before:]
    log = list(result.search_log or [])
    if not result.found:
        return {"status": "refused", "source": result.source,
                "reason": log[-1] if log else "", "blocked": blocked}
    ref = getattr(result.citation, "reference_id", None)
    chosen = [e for e in captured if e.km_value == result.value and e.reference_id == ref
              and e.conditions == result.commentary]
    if not chosen:
        return {"status": "answered_unidentified", "source": result.source,
                "value": result.value, "reason": "returned row could not be identified",
                "blocked": blocked}
    entry = chosen[-1]
    prep = result.preparation
    return {
        "status": "answered", "source": result.source, "entry": entry,
        "notes": " | ".join(result.row_notes or []),
        "discloses_preparation": bool(prep is not None and prep.differs_for(quantity)),
        "discloses_variant": bool(result.variant is not None and result.variant.status == "variant"),
        "wide_spread": bool(result.wide_spread),
        "candidate_references": list(result.candidate_references or []),
        "chosen_because": result.chosen_because or "",
        "blocked": blocked,
    }


def entry_fields(prefix: str, entry, labels: dict | None) -> dict:
    out = {
        f"{prefix}_value": "" if entry is None else repr(float(entry.km_value)),
        f"{prefix}_unit": "" if entry is None else entry.unit,
        f"{prefix}_organism": "" if entry is None else entry.organism,
        f"{prefix}_compound": "" if entry is None else entry.substrate,
        f"{prefix}_reference": "" if entry is None else (entry.reference_id or ""),
        f"{prefix}_commentary": "" if entry is None else (entry.conditions or ""),
    }
    for name in PRIMARY + SECONDARY + ("primary_error", "any_error"):
        out[f"{prefix}_{name}"] = "" if labels is None else int(bool(labels[name]))
    return out


def run_query(query: tuple) -> dict:
    import brenda_client as bc

    rel, organism, compound, quantity = query
    rows = ROWS[(rel, quantity)]
    named = [e for e in rows if has_compound_name(e)]

    same = [e for e in named
            if bc.organism_matches(e.organism or "", organism)
            and bc.substrate_matches(e.substrate or "", compound)]
    classes = collections.Counter(row_labels(e, quantity)["row_class"] for e in same)

    b1 = next((e for e in named if norm(compound) in norm(e.substrate)), None)
    b2 = next((e for e in named
               if norm(e.organism) == norm(organism) and norm(e.substrate) == norm(compound)), None)
    c = resolve(rel, organism, compound, quantity)

    line = {
        "page": rel, "ec": PAGES[rel]["ec"], "organism": organism, "compound": compound,
        "quantity": quantity,
        "n_rows_same_organism_compound": len(same),
        "n_usable_rows": classes.get("usable", 0),
        "has_usable_row": int(classes.get("usable", 0) > 0),
        "row_classes": ";".join(f"{k}={v}" for k, v in sorted(classes.items())),
    }
    line.update(entry_fields("b1", b1, None if b1 is None else score(b1, quantity, organism, compound)))
    line.update(entry_fields("b2", b2, None if b2 is None else score(b2, quantity, organism, compound)))
    line["b1_status"] = "answered" if b1 is not None else "refused"
    line["b2_status"] = "answered" if b2 is not None else "refused"

    c_entry = c.get("entry")
    line.update(entry_fields("c", c_entry,
                             None if c_entry is None else score(c_entry, quantity, organism, compound)))
    line["c_status"] = c["status"]
    line["c_source"] = c.get("source", "")
    line["c_reason"] = c.get("reason", "") or c.get("chosen_because", "")
    line["c_row_notes"] = c.get("notes", "")
    line["c_discloses_preparation"] = int(c.get("discloses_preparation", False))
    line["c_discloses_variant"] = int(c.get("discloses_variant", False))
    line["c_wide_spread"] = int(c.get("wide_spread", False))
    line["c_exact_compound_name"] = (
        "" if c_entry is None else int(norm(c_entry.substrate) == norm(compound)))
    line["c_network_requests_refused"] = len(c["blocked"])
    line["c_hosts_refused"] = ";".join(sorted(set(c["blocked"])))
    return line


# ---------------------------------------------------------------- summary ----

def summarise(lines: list[dict]) -> dict:
    out: dict = {"n_queries": len(lines),
                 "n_queries_with_usable_row": sum(q["has_usable_row"] for q in lines)}
    with_usable = [q for q in lines if q["has_usable_row"]]
    without = [q for q in lines if not q["has_usable_row"]]
    for p in ("b1", "b2", "c"):
        answered = [q for q in lines if q[f"{p}_status"] == "answered"]
        refused = [q for q in lines if q[f"{p}_status"] == "refused"]
        other = [q for q in lines if q[f"{p}_status"] not in ("answered", "refused")]
        s: dict = {
            "answered": frac(len(answered), len(lines)),
            "refused": frac(len(refused), len(lines)),
            "exception_or_unidentified": frac(len(other), len(lines)),
            "of_answered": {},
        }
        for name in PRIMARY + SECONDARY + ("primary_error", "any_error"):
            s["of_answered"][name] = frac(sum(int(q[f"{p}_{name}"]) for q in answered), len(answered))
        clean = [q for q in answered if not int(q[f"{p}_any_error"])]
        s["of_answered"]["clean"] = frac(len(clean), len(answered))
        s["clean_answer_of_all_queries"] = frac(len(clean), len(lines))
        s["erroneous_answer_of_all_queries"] = frac(len(answered) - len(clean), len(lines))
        s["primary_error_answer_of_all_queries"] = frac(
            sum(int(q[f"{p}_primary_error"]) for q in answered), len(lines))
        s["with_usable_row"] = {
            "clean_answer": frac(sum(1 for q in clean if q["has_usable_row"]), len(with_usable)),
            "erroneous_answer": frac(sum(1 for q in answered if q["has_usable_row"]
                                         and int(q[f"{p}_any_error"])), len(with_usable)),
            "refused_lost_coverage": frac(sum(1 for q in refused if q["has_usable_row"]),
                                          len(with_usable)),
        }
        s["without_usable_row"] = {
            "refused_correctly": frac(sum(1 for q in refused if not q["has_usable_row"]), len(without)),
            "answered": frac(sum(1 for q in answered if not q["has_usable_row"]), len(without)),
        }
        if p == "c":
            s["refusal_sources"] = dict(sorted(collections.Counter(
                q["c_source"] for q in refused).items()))
            s["refusal_sources_where_usable_row_existed"] = dict(sorted(collections.Counter(
                q["c_source"] for q in refused if q["has_usable_row"]).items()))
            s["answer_sources"] = dict(sorted(collections.Counter(
                q["c_source"] for q in answered).items()))
            prep = [q for q in answered if int(q["c_altered_prep"])]
            s["altered_prep_answers_disclosed_in_result"] = frac(
                sum(q["c_discloses_preparation"] for q in prep), len(prep))
            s["answers_with_other_spelling_or_stereo_form_of_compound"] = frac(
                sum(1 for q in answered if not q["c_exact_compound_name"]), len(answered))
            s["answers_flagged_wide_spread"] = frac(
                sum(q["c_wide_spread"] for q in answered), len(answered))
            s["queries_with_refused_network_requests"] = frac(
                sum(1 for q in lines if q["c_network_requests_refused"]), len(lines))
            s["network_requests_refused"] = sum(q["c_network_requests_refused"] for q in lines)
        s["distinct_rows_returned"] = len({
            (q["page"], q["quantity"], q[f"{p}_value"], q[f"{p}_reference"], q[f"{p}_organism"],
             q[f"{p}_compound"], q[f"{p}_commentary"]) for q in answered})
        out[p] = s
    c_answered = [q for q in lines if q["c_status"] == "answered"]
    out["c_returned_the_row_b2_returned"] = frac(
        sum(1 for q in c_answered
            if (q["c_value"], q["c_reference"], q["c_commentary"], q["c_compound"])
            == (q["b2_value"], q["b2_reference"], q["b2_commentary"], q["b2_compound"])),
        len(c_answered))
    return out


def table(title: str, s: dict) -> list[str]:
    md = [f"### {title}", "",
          f"Queries: {s['n_queries']}; with at least one usable row: "
          f"{s['n_queries_with_usable_row']}; with none: "
          f"{s['n_queries'] - s['n_queries_with_usable_row']}.", "",
          "| measure (k/n, Wilson 95%) | B1 naive first-hit | B2 filtered first-hit | C Caterva |",
          "|---|---|---|---|"]

    def row(label, getter):
        md.append(f"| {label} | " + " | ".join(show(getter(s[p])) for p in ("b1", "b2", "c")) + " |")

    row("answered, of all queries", lambda x: x["answered"])
    row("refused, of all queries", lambda x: x["refused"])
    row("clean answer, of all queries", lambda x: x["clean_answer_of_all_queries"])
    row("answer with any error, of all queries", lambda x: x["erroneous_answer_of_all_queries"])
    row("answer with a primary error, of all queries", lambda x: x["primary_error_answer_of_all_queries"])
    for name, label in (("wrong_organism", "wrong organism"), ("wrong_compound", "wrong compound"),
                        ("variant_mutant", "variant returned: mutant"),
                        ("variant_isozyme", "variant returned: named isozyme"),
                        ("altered_prep", "altered preparation"),
                        ("primary_error", "any primary error"),
                        ("construct", "construct / cosolvent (secondary)"),
                        ("predicted", "predicted value (secondary)"),
                        ("flagged", "parser-flagged row (secondary)"),
                        ("any_error", "any error"), ("clean", "clean")):
        row(f"{label}, of answers", lambda x, n=name: x["of_answered"][n])
    row("usable row exists: clean answer", lambda x: x["with_usable_row"]["clean_answer"])
    row("usable row exists: answer with any error", lambda x: x["with_usable_row"]["erroneous_answer"])
    row("usable row exists: refused (lost coverage)",
        lambda x: x["with_usable_row"]["refused_lost_coverage"])
    row("no usable row: refused (correct refusal)",
        lambda x: x["without_usable_row"]["refused_correctly"])
    row("no usable row: answered", lambda x: x["without_usable_row"]["answered"])
    md.append("")
    return md


# ------------------------------------------------------------ labelled set ---

def labelled_set() -> dict:
    table_: dict = {}
    with open(LABELLED_TSV, encoding="utf-8", newline="") as fh:
        for rec in csv.DictReader(fh, delimiter="\t"):
            key = (rec["reference_id"], float(rec["km_mM"]))
            if key in table_:
                raise SystemExit(f"labelled set: duplicate (reference, value) {key}")
            table_[key] = rec
    return table_


def labelled_lookup(table_: dict, reference, value) -> str:
    if reference in (None, "") or value in (None, ""):
        return ""
    rec = table_.get((str(reference), float(value)))
    return rec["isozyme"] if rec else "not in labelled set"


def isoform_check(lines: list[dict], labels: dict) -> tuple[list[dict], dict]:
    """The labelled human hexokinase / D-glucose / Km rows: which protein each
    policy's row belongs to, and the resolver asked for each isozyme by name."""
    import protein_variant

    out_rows: list[dict] = []
    summary: dict = {"labelled_rows": len(labels),
                     "labelled_isozymes": dict(sorted(collections.Counter(
                         r["isozyme"] for r in labels.values()).items()))}
    by_class = collections.Counter()
    for rec in labels.values():
        verdict = protein_variant.classify(rec["commentary"])
        kind = verdict.kind if verdict.status == "variant" else verdict.status
        by_class[f"{rec['isozyme']} / classifier: {kind}"] += 1
    summary["labelled_isozyme_by_variant_classifier"] = dict(sorted(by_class.items()))

    base = [q for q in lines if q["page"] == LABELLED_PAGE and q["organism"] == "Homo sapiens"
            and q["compound"] == "D-glucose" and q["quantity"] == "km"]
    summary["default_query_found"] = len(base)
    for q in base:
        for p in ("b1", "b2", "c"):
            out_rows.append({
                "asked_isoform": "", "policy": p, "status": q[f"{p}_status"],
                "source": q["c_source"] if p == "c" else "",
                "value_mM": q[f"{p}_value"], "reference": q[f"{p}_reference"],
                "organism": q[f"{p}_organism"], "commentary": q[f"{p}_commentary"],
                "labelled_isozyme": labelled_lookup(labels, q[f"{p}_reference"], q[f"{p}_value"]),
                "classifier_variant": (
                    "" if q[f"{p}_status"] != "answered" else
                    "mutant" if int(q[f"{p}_variant_mutant"]) else
                    "isozyme" if int(q[f"{p}_variant_isozyme"]) else "not a variant"),
                "matches_asked": "",
                "reason": q["c_reason"] if p == "c" else "",
            })
    c_default = resolve(LABELLED_PAGE, "Homo sapiens", "D-glucose", "km")
    refs = c_default.get("candidate_references", [])
    summary["c_default_candidate_references"] = refs
    summary["c_default_candidate_reference_isozymes"] = {
        ref: sorted({r["isozyme"] for (rid, _), r in labels.items() if rid == str(ref)})
        for ref in refs}
    summary["c_default_distinct_isozymes_among_candidate_references"] = sorted(
        {iso for isos in summary["c_default_candidate_reference_isozymes"].values() for iso in isos})

    right = answered = 0
    for isoform in ISOFORMS_ASKED:
        c = resolve(LABELLED_PAGE, "Homo sapiens", "D-glucose", "km", isoform=isoform)
        entry = c.get("entry")
        label = "" if entry is None else labelled_lookup(labels, entry.reference_id, entry.km_value)
        lab = None if entry is None else row_labels(entry, "km")
        match = "" if entry is None else int(label == isoform)
        if entry is not None:
            answered += 1
            right += int(label == isoform)
        out_rows.append({
            "asked_isoform": isoform, "policy": "c", "status": c["status"],
            "source": c.get("source", ""),
            "value_mM": "" if entry is None else repr(float(entry.km_value)),
            "reference": "" if entry is None else entry.reference_id,
            "organism": "" if entry is None else entry.organism,
            "commentary": "" if entry is None else (entry.conditions or ""),
            "labelled_isozyme": label,
            "classifier_variant": ("" if lab is None else "mutant" if lab["variant_mutant"]
                                   else "isozyme" if lab["variant_isozyme"] else "not a variant"),
            "matches_asked": match,
            "reason": c.get("reason", "") or c.get("chosen_because", ""),
        })
    summary["asked_by_isoform"] = {
        "isoforms_asked": list(ISOFORMS_ASKED),
        "answered": frac(answered, len(ISOFORMS_ASKED)),
        "answered_with_row_of_the_labelled_isozyme": frac(right, len(ISOFORMS_ASKED)),
    }
    return out_rows, summary


# -------------------------------------------------------------------- main ---

def init_worker(http_recorded):
    BLOCKED.clear()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--jobs", type=int, default=max(1, min(4, os.cpu_count() or 1)),
                    help="worker processes (results do not depend on it)")
    ap.add_argument("--http-recorded", default=None,
                    help="directory of committed http recordings to answer from "
                         "(Tests/fixtures/recorded/http); default: refuse every request")
    ap.add_argument("--tag", default="", help="suffix for the output file names")
    ap.add_argument("--only", default=None, help="substring of a page path (debugging only)")
    args = ap.parse_args()

    go_offline(args.http_recorded)
    load_everything()

    import fallback_logic as fl

    rels = [r for r in PAGES if not args.only or args.only in r]
    queries: list[tuple] = []
    row_lines: list[dict] = []
    census: dict = {}
    for rel in rels:
        census[rel] = {"ec": PAGES[rel]["ec"], "ec_printed_on_page": PAGES[rel]["ec_printed"],
                       "sha256": PAGES[rel]["sha256"], "tables": {}}
        for q in QUANTITIES:
            rows = ROWS[(rel, q)]
            raw = raw_numeric_rows(PAGES[rel]["html"], fl.QUANTITY_TABLE_LABELS[q])
            classes = collections.Counter()
            seen = set()
            for index, e in enumerate(rows):
                lab = row_labels(e, q)
                classes[lab["row_class"]] += 1
                named = has_compound_name(e)
                row_lines.append({
                    "page": rel, "ec": PAGES[rel]["ec"], "quantity": q, "row_index": index,
                    "value": repr(float(e.km_value)), "unit": e.unit,
                    "compound": e.substrate if named else "", "has_compound_name": int(named),
                    "organism": e.organism, "reference": e.reference_id or "",
                    "commentary": e.conditions or "", "table_scoped": int(e.table_scoped),
                    "row_class": lab["row_class"], "variant_status": lab["variant_status"],
                    "preparation_status": lab["preparation_status"],
                    **{k: int(lab[k]) for k in ("flagged", "predicted", "variant_mutant",
                                                "variant_isozyme", "altered_prep", "construct")},
                })
                if named and (e.organism, e.substrate) not in seen:
                    seen.add((e.organism, e.substrate))
                    queries.append((rel, e.organism, e.substrate, q))
            census[rel]["tables"][q] = {
                "table_container_found": raw is not None,
                "numeric_rows_in_container": raw,
                "rows_parsed": len(rows),
                "rows_not_yielded_by_parser": None if raw is None else raw - len(rows),
                "rows_without_compound_name": sum(1 for e in rows if not has_compound_name(e)),
                "row_classes": dict(sorted(classes.items())),
                "queries": len(seen),
            }
    queries.sort()

    if args.jobs > 1 and len(queries) > 8:
        import multiprocessing as mp

        with mp.get_context("fork").Pool(args.jobs, initializer=init_worker,
                                         initargs=(args.http_recorded,)) as pool:
            lines = pool.map(run_query, queries, chunksize=4)
    else:
        lines = [run_query(q) for q in queries]
    lines.sort(key=lambda r: (r["page"], r["quantity"], r["organism"], r["compound"]))

    labels = labelled_set()
    for q in lines:
        on_labelled = (q["page"] == LABELLED_PAGE and q["organism"] == "Homo sapiens"
                       and q["quantity"] == "km")
        for p in ("b1", "b2", "c"):
            q[f"{p}_labelled_isozyme"] = (
                labelled_lookup(labels, q[f"{p}_reference"], q[f"{p}_value"])
                if on_labelled and q["compound"] == "D-glucose" and q[f"{p}_status"] == "answered"
                else "")

    RESULTS.mkdir(parents=True, exist_ok=True)
    tag = args.tag

    def write_csv(name: str, records: list[dict]) -> None:
        with open(RESULTS / name, "w", encoding="utf-8", newline="") as fh:
            if not records:
                return
            writer = csv.DictWriter(fh, fieldnames=list(records[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)

    write_csv(f"devset_rows{tag}.csv", row_lines)
    write_csv(f"devset_queries{tag}.csv", lines)

    summary: dict = {
        "what": "development-set benchmark; see paper/benchmark/README.md for its limits",
        "command": "paper/benchmark/run_devset.py"
                   + (f" --http-recorded {args.http_recorded}" if args.http_recorded else "")
                   + (f" --tag {tag}" if tag else "") + (f" --only {args.only}" if args.only else ""),
        "network": ("requests with a committed recording answered from it, every other refused"
                    if args.http_recorded else "every request refused"),
        "pages": census,
        "totals": {
            "pages": len(rels),
            "rows_parsed": len(row_lines),
            "rows_by_class": dict(sorted(collections.Counter(
                r["row_class"] for r in row_lines).items())),
            "rows_by_quantity": dict(sorted(collections.Counter(
                r["quantity"] for r in row_lines).items())),
            "rows_without_compound_name": sum(1 for r in row_lines if not r["has_compound_name"]),
        },
        "overall": summarise(lines),
        "by_quantity": {q: summarise([x for x in lines if x["quantity"] == q]) for q in QUANTITIES},
        "by_page": {rel: summarise([x for x in lines if x["page"] == rel]) for rel in rels},
        "excluding_the_recorded_hexokinase_page": summarise(
            [x for x in lines if x["page"] != LABELLED_PAGE]),
        "queries_with_one_candidate_row": summarise(
            [x for x in lines if x["n_rows_same_organism_compound"] == 1]),
        "queries_with_several_candidate_rows": summarise(
            [x for x in lines if x["n_rows_same_organism_compound"] > 1]),
    }
    iso_rows, iso_summary = ([], {})
    if LABELLED_PAGE in rels:
        iso_rows, iso_summary = isoform_check(lines, labels)
        write_csv(f"devset_isoform{tag}.csv", iso_rows)
    summary["labelled_hexokinase_isozymes"] = iso_summary

    with open(RESULTS / f"devset_summary{tag}.json", "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, sort_keys=True, ensure_ascii=False)
        fh.write("\n")

    md = ["# Development-set benchmark: summary", "",
          "Generated by `" + summary["command"] + "`. Network: " + summary["network"] + ".",
          "Every proportion is k/n with a Wilson 95% interval. This is a development set and "
          "the labels are the tool's own classifiers: read `paper/benchmark/README.md`.", "",
          "## Pages and rows", "",
          "| page | EC | quantity | numeric rows in table | rows parsed | usable | mutant | isozyme "
          "| altered prep. | construct | predicted | flagged | queries |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for rel in rels:
        for q in QUANTITIES:
            t = census[rel]["tables"][q]
            if not t["rows_parsed"] and not t["table_container_found"]:
                continue
            rc = t["row_classes"]
            raw = "no container" if t["numeric_rows_in_container"] is None else t["numeric_rows_in_container"]
            md.append(
                f"| {rel} | {census[rel]['ec']}{'' if census[rel]['ec_printed_on_page'] else ' (assigned)'} "
                f"| {q} | {raw} | {t['rows_parsed']} | {rc.get('usable', 0)} | "
                f"{rc.get('variant_mutant', 0)} | {rc.get('variant_isozyme', 0)} | "
                f"{rc.get('altered_prep', 0)} | {rc.get('construct', 0)} | {rc.get('predicted', 0)} | "
                f"{rc.get('flagged', 0)} | {t['queries']} |")
    tot = summary["totals"]
    md += ["", f"Total: {tot['pages']} pages, {tot['rows_parsed']} parsed rows "
               f"({', '.join(f'{k}: {v}' for k, v in tot['rows_by_class'].items())}); "
               f"{tot['rows_without_compound_name']} rows carry no compound name and define no query; "
               f"{len(lines)} queries.", "", "## Results", ""]
    md += table("All pages", summary["overall"])
    md += table("All pages except the recorded hexokinase page",
                summary["excluding_the_recorded_hexokinase_page"])
    md += table("Queries whose organism and compound have exactly one row on the page "
                "(B2 and C can only return that row or refuse)",
                summary["queries_with_one_candidate_row"])
    md += table("Queries whose organism and compound have several rows on the page "
                "(the only queries where a selection is made)",
                summary["queries_with_several_candidate_rows"])
    for q in QUANTITIES:
        md += table(f"Quantity: {q}", summary["by_quantity"][q])
    c = summary["overall"]["c"]
    md += ["## Non-independence", "",
           "Queries are not independent draws. Distinct rows returned over all queries: "
           + ", ".join(f"{name} {summary['overall'][p]['distinct_rows_returned']}"
                       for p, name in (("b1", "B1"), ("b2", "B2"), ("c", "C")))
           + f". C returned the very row B2 returned in "
             f"{show(summary['overall']['c_returned_the_row_b2_returned'])} of its answers.", ""]
    md += ["## Caterva's refusals and disclosures (all pages)", "",
           f"- refusals by stated source: {json.dumps(c['refusal_sources'])}",
           f"- refusals where a usable row existed, by source: "
           f"{json.dumps(c['refusal_sources_where_usable_row_existed'])}",
           f"- answers by source: {json.dumps(c['answer_sources'])}",
           f"- altered-preparation answers whose result object states the preparation: "
           f"{show(c['altered_prep_answers_disclosed_in_result'])}",
           f"- answers carrying another spelling or stereo form of the compound asked for "
           f"(accepted by `substrate_matches`): "
           f"{show(c['answers_with_other_spelling_or_stereo_form_of_compound'])}",
           f"- answers the resolver itself marks as a >100-fold spread: "
           f"{show(c['answers_flagged_wide_spread'])}",
           f"- queries during which the resolver attempted a network request that was refused: "
           f"{show(c['queries_with_refused_network_requests'])} "
           f"({c['network_requests_refused']} requests)", ""]
    md += ["## By page", ""]
    for rel in rels:
        md += table(rel, summary["by_page"][rel])
    if iso_summary:
        md += ["## Labelled set: human hexokinase, D-glucose, Km (25 hand-labelled rows)", "",
               f"Labelled isozymes: {json.dumps(iso_summary['labelled_isozymes'])}.", "",
               "| asked isoform | policy | status | value (mM) | BRENDA ref | hand label | "
               "variant classifier | matches asked |", "|---|---|---|---|---|---|---|---|"]
        for r in iso_rows:
            md.append(f"| {r['asked_isoform'] or '(none)'} | {r['policy']} | {r['status']} "
                      f"{r['source']} | {r['value_mM']} | {r['reference']} | {r['labelled_isozyme']} | "
                      f"{r['classifier_variant']} | {r['matches_asked']} |")
        a = iso_summary["asked_by_isoform"]
        md += ["", f"With no isoform asked, the rows C chose among came from references "
                   f"{', '.join(iso_summary['c_default_candidate_references']) or '(none listed)'}, "
                   f"hand-labelled as: "
                   f"{', '.join(iso_summary['c_default_distinct_isozymes_among_candidate_references'])}.",
               f"Asked by isoform name ({len(ISOFORMS_ASKED)} queries): answered "
               f"{show(a['answered'])}; answered with a row hand-labelled as that isozyme "
               f"{show(a['answered_with_row_of_the_labelled_isozyme'])}.", ""]
    (RESULTS / f"devset_summary{tag}.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    o = summary["overall"]
    print(f"{len(rels)} pages, {len(row_lines)} rows, {len(lines)} queries "
          f"({o['n_queries_with_usable_row']} with a usable row)")
    for p in ("b1", "b2", "c"):
        print(f"  {p}: answered {show(o[p]['answered'])}; any error of answers "
              f"{show(o[p]['of_answered']['any_error'])}; clean of all "
              f"{show(o[p]['clean_answer_of_all_queries'])}")
    print(f"written to {RESULTS.relative_to(ROOT)}/devset_*{tag}.*")
    return 0


if __name__ == "__main__":
    sys.exit(main())
