#!/usr/bin/env python3
"""Third held-out benchmark, as paper/heldout3/PROTOCOL.md states.

    .venv/bin/python paper/heldout3/benchmark.py fetch            # BRENDA, 10 s apart, resumable
    .venv/bin/python paper/heldout3/benchmark.py run              # policies, labelling tasks, no score
    .venv/bin/python paper/heldout3/benchmark.py run --offline    # the same from the saved HTTP cache
    .venv/bin/python paper/heldout3/benchmark.py score            # needs both annotators' labels

--data DIR reads and writes another directory laid out like this one. The code
was tried that way on the second benchmark's pages, which are development data.

This is paper/heldout2/benchmark.py with four changes, and nothing else:

1. the walk starts at rank 516 and skips EC numbers either earlier benchmark
   read (`EARLIER`);
2. two more policies run on the same resolver in the same process, each with
   one set of opt-ins added (`fallback_logic.resolve_kinetic_value` is swapped
   for a wrapper that adds them while that arm runs, so no file of either
   earlier benchmark is edited):
   * **C+**, `allow_altered=True`: returns exactly the rows ADR 0184 refuses
     and nothing else, so C minus C+ is that rule and nothing else;
   * **C++**, `allow_altered=True` and `allow_variants=True`: every opt-in a
     user can pass. It is NOT the behaviour before ADR 0184 -- laboratory
     mutants have been withheld since long before it (DEVIATIONS.md, 1);
3. the rivals C is compared against are B2, B3, B5, C+ and C++, and the primary
   outcome is C minus C+;
4. `allele` is a row status, counted as an error in the primary analysis and as
   usable in a named sensitivity analysis (PROTOCOL.md, Labels).

The queries and the keyword filters read the page through
paper/heldout/page_reader.py, which shares no code with Caterva; only policies
C and C+ run the resolver. The HTTP cache, query call and organism
normalisation are run_heldout.py's, reused.
"""
from __future__ import annotations

import argparse
import collections
import contextlib
import csv
import datetime as dt
import gzip
import hashlib
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
FIRST = ROOT / "paper" / "heldout"
SECOND = ROOT / "paper" / "heldout2"
sys.path.insert(0, str(FIRST))

import enumerate_page_queries as epq  # noqa: E402
import keyword_baselines as kb  # noqa: E402
import page_reader as pr  # noqa: E402

FIRST_RANK, TARGET, MAX_READ, MIN_KM_ROWS, WAIT_S = 516, 80, 450, 10, 10.0
POLICIES = ("B2", "B3", "B5", "C", "C+", "C++")
RIVALS = ("B2", "B3", "B5", "C+", "C++")
#: The arm the primary outcome compares C against (PROTOCOL.md, Outcomes).
PRIMARY_RIVAL = "C+"
#: Per arm, the opt-ins added to the resolver call. `allow_altered` alone is
#: ADR 0184's rule and nothing else: on the second benchmark's pages
#: (development data) adding `allow_variants` as well returned 13 laboratory
#: mutants that the December 26 resolver had refused too, for a rule that
#: predates ADR 0184 (DEVIATIONS.md, 1).
OPT_INS = {"C+": {"allow_altered": True},
           "C++": {"allow_altered": True, "allow_variants": True}}
SEED, DRAWS = 20261227, 10_000
BATCH = 300
STATUSES = ("usable", "variant", "allele", "tagged", "isozyme", "altered", "computed", "unsure")
#: Statuses that make a returned row a wrong answer (PROTOCOL.md, Labels).
WRONG_STATUSES = ("variant", "allele", "tagged", "altered")
TASK_FIELDS = ["id", "ec", "enzyme_name", "quantity", "query_organism", "query_compound",
               "row_organism", "row_compound", "row_value", "row_commentary"]


def read_csv(path: Path, delimiter: str = ",") -> list[dict]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter=delimiter))


def write_csv(path: Path, fields: list[str], rows: list[dict], delimiter: str = ",") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        out = csv.DictWriter(fh, fields, delimiter=delimiter, lineterminator="\n", extrasaction="ignore")
        out.writeheader()
        out.writerows(rows)


# ------------------------------------------------------------------ fetch ---

def mentioned() -> set[str]:
    """EC numbers written in a tracked file outside the enzyme index and paper/."""
    text = subprocess.run(
        ["git", "grep", "-I", "-o", "-h", "-E", r"[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+",
         "--", ".", ":(exclude)caterva/enzymes/data", ":(exclude)paper"],
        cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return set(text.split())


def earlier() -> set[str]:
    """EC numbers read for the first or the second benchmark."""
    seen = set()
    for log in (FIRST / "fetch_log.tsv", SECOND / "fetch_log.tsv"):
        if log.exists():
            seen |= {r["ec"] for r in read_csv(log, "\t")}
    for pages in (FIRST / "pages", SECOND / "pages"):
        seen |= {p.name[len("brenda_"):-len(".html.gz")] for p in pages.glob("brenda_*.html.gz")}
    return seen


def valued_km_rows(html: str) -> int:
    from bs4 import BeautifulSoup
    return sum(r["has_value"] for r in pr.read_table(BeautifulSoup(html, "lxml"), "km")["rows"])


def fetch(data: Path) -> int:
    skip = mentioned() | earlier()
    walk = [r["ec"] for r in read_csv(FIRST / "ranking.tsv", "\t")
            if int(r["rank"]) >= FIRST_RANK and r["ec"] not in skip]
    log, pages = data / "fetch_log.tsv", data / "pages"
    pages.mkdir(parents=True, exist_ok=True)
    fields = ["ec", "fetched_utc", "http_status", "bytes", "sha256", "km_rows", "eligible"]
    if not log.exists():
        write_csv(log, fields, [], "\t")
    done = read_csv(log, "\t")
    names, read = {r["ec"] for r in done}, len(done)
    eligible = sum(r["eligible"] == "yes" for r in done)
    for ec in walk:
        if eligible >= TARGET or read >= MAX_READ:
            break
        if ec in names:
            continue
        request = urllib.request.Request(
            f"https://www.brenda-enzymes.org/enzyme.php?ecno={ec}",
            headers={"User-Agent": "kinetics-benchmark/1.0 (research; one page per 10 s)"})
        body = None
        for attempt in range(1, 5):
            try:
                with urllib.request.urlopen(request, timeout=300) as answer:
                    body, status = answer.read(), answer.status
                break
            except urllib.error.HTTPError as exc:
                if exc.code == 404:
                    body, status = b"", 404
                    break
                what = f"HTTP {exc.code}"
            except Exception as exc:  # noqa: BLE001 - logged, retried, then the walk stops
                what = type(exc).__name__
            print(f"{ec}: attempt {attempt} failed: {what}", flush=True)
            time.sleep(WAIT_S * attempt)
        if body is None:
            print(f"STOP: {ec} not read in four attempts. Run again to go on from here.", flush=True)
            return 1
        n = valued_km_rows(body.decode("utf-8", "replace")) if body else 0
        ok = n >= MIN_KM_ROWS
        if ok:
            (pages / f"brenda_{ec}.html.gz").write_bytes(gzip.compress(body, mtime=0))
        with log.open("a", encoding="utf-8") as fh:
            fh.write(f"{ec}\t{dt.datetime.now(dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ}\t{status}\t{len(body)}\t"
                     f"{hashlib.sha256(body).hexdigest()}\t{n}\t{'yes' if ok else 'no'}\n")
        read += 1
        eligible += ok
        print(f"{read:3d} {ec:14s} km_rows={n:4d} ({eligible}/{TARGET})", flush=True)
        time.sleep(WAIT_S)
    print(f"DONE: read {read}, eligible {eligible}")
    return 0


# -------------------------------------------------------------------- run ---

def same_row(entry, row: dict, compound: bool, commentary: bool) -> bool:
    ns = epq.nospace
    return (row["has_value"] and entry.km_value == pr.value_number(row)
            and epq.first_reference(entry.reference_id) == epq.first_reference(row["reference"])
            and ns(entry.organism) == ns(row["organism"])
            and (not compound or ns(entry.substrate) == ns(row["compound"]))
            and (not commentary or ns(entry.conditions) == ns(row["commentary"])))


def page_index(entry, rows: list[dict]) -> tuple[int | None, str]:
    for compound, commentary, how in ((True, True, "exact"), (False, True, "compound cell differs"),
                                      (True, False, "commentary cell differs")):
        hits = [r["index"] for r in rows if same_row(entry, r, compound, commentary)]
        if hits:
            return hits[0], how if len(hits) == 1 else f"{how}, first of {len(hits)} identical"
    return None, "not found on the page"


@contextlib.contextmanager
def opt_ins(policy: str):
    """`fallback_logic.resolve_kinetic_value` with one arm's opt-ins on.

    run_heldout.resolve looks the function up on the module when it calls it,
    so swapping the attribute here changes that one call and nothing else. No
    file of the first or second benchmark is edited.
    """
    import fallback_logic as fl

    real, flags = fl.resolve_kinetic_value, OPT_INS[policy]
    fl.resolve_kinetic_value = lambda *a, **kw: real(*a, **{**kw, **flags})
    try:
        yield
    finally:
        fl.resolve_kinetic_value = real


def run(data: Path, offline: bool) -> int:
    import run_heldout as rh

    rh.CACHE_DIR = data / "http_cache"
    # PubChem refuses this network address (heldout_run_meta.json). It is not
    # asked again; the resolver gets the refusal it gave.
    rh.REFUSING_HOSTS["pubchem.ncbi.nlm.nih.gov"] = {"status": 503, "body": "{}"}
    rh.install_http_cache(offline)
    names = rh.enzyme_names()
    sample = [r for r in read_csv(data / "fetch_log.tsv", "\t") if r["eligible"] == "yes"]
    lines, tasks = [], {}
    for n, rec in enumerate(sample, 1):
        ec = rec["ec"]
        raw = gzip.decompress((data / "pages" / f"brenda_{ec}.html.gz").read_bytes())
        assert hashlib.sha256(raw).hexdigest() == rec["sha256"], f"{ec}: page is not the one logged"
        html = raw.decode("utf-8", "replace")
        rh.PAGES[ec] = {"html": html}
        for q, table in pr.read_tables(html).items():
            rows = table["rows"]
            rh.ROWS[ec, q] = []          # resolve() maps to the parser's rows; not used here
            rule = epq.page_rule(ec, q, rows)
            asked = [(f"{ec}:{q}:a{x['page_rank']}", x) for x in rule["answerable"]]
            if rule["unanswerable"]:
                asked.append((f"{ec}:{q}:u", rule["unanswerable"]))
            for qid, query in asked:
                key = (pr.norm(query["organism"]), pr.norm(query["compound"]))
                exact = [r for r in rows if r["has_value"] and (pr.norm(r["organism"]), pr.norm(r["compound"])) == key]
                base = {"query_id": qid, "ec": ec, "quantity": q, "kind": query["kind"],
                        "query_organism": query["organism"], "query_compound": query["compound"],
                        "matching_rows": len(exact)}
                picked = {p: next((r for r in exact if not kb.RULES[p](r["commentary"])), None)
                          for p in ("B2", "B3", "B5")}
                for policy, row in picked.items():
                    lines.append(dict(base, policy=policy, status="answered" if row else "refused",
                                      row_id=f"{ec}:{q}:p{row['index']}" if row else ""))
                for policy in ("C", "C+", "C++"):
                    with (opt_ins(policy) if policy in OPT_INS else contextlib.nullcontext()):
                        answer = rh.resolve(query)
                    entry = answer.get("entry")
                    line = dict(base, policy=policy, status=answer["status"], row_id="",
                                c_source=answer.get("source", ""),
                                c_reason=rh.clean(answer.get("reason", "")),
                                c_notes=rh.clean(answer.get("notes", "")),
                                c_hosts_failed=answer["hosts_failed"])
                    if entry is not None:
                        index, how = page_index(entry, rows)
                        line["c_row_match"] = how
                        tail = qid.rsplit(":", 1)[1]
                        if index is None:
                            line["row_id"] = f"{ec}:{q}:x{tail}" + policy.count("+") * "+"
                            picked[policy] = {"organism": entry.organism, "compound": entry.substrate,
                                              "value_text": rh.value_text(entry), "commentary": entry.conditions or ""}
                        else:
                            line["row_id"] = f"{ec}:{q}:p{index}"
                            picked[policy] = rows[index]
                    lines.append(line)
                for line in lines[-len(POLICIES):]:
                    row = picked.get(line["policy"])
                    if row is None:
                        continue
                    line.update(row_value=row["value_text"], row_organism=row["organism"],
                                row_compound=row["compound"], row_commentary=row["commentary"])
                    task = "M" + hashlib.sha256(f"caterva-heldout3|{qid}|{line['row_id']}".encode()).hexdigest()[:16]
                    tasks[task] = {
                        "id": task, "ec": ec, "enzyme_name": names.get(ec, ""),
                        "quantity": epq.PROTOCOL_SPELLING[q], "query_organism": query["organism"],
                        "query_compound": query["compound"], "row_organism": row["organism"],
                        "row_compound": row["compound"], "row_value": f"{row['value_text']} {pr.UNITS[q]}",
                        "row_commentary": row["commentary"], "query_id": qid, "row_id": line["row_id"]}
        print(f"[{n}/{len(sample)}] {ec}", flush=True)
    write_csv(data / "queries.csv",
              ["query_id", "ec", "quantity", "kind", "query_organism", "query_compound", "matching_rows",
               "policy", "status", "row_id", "row_value", "row_organism", "row_compound", "row_commentary",
               "c_source", "c_reason", "c_notes", "c_row_match", "c_hosts_failed"], lines)
    ordered = [tasks[t] for t in sorted(tasks, key=lambda t: hashlib.sha256(t.encode()).hexdigest())]
    for old in (data / "labels" / "tasks").glob("batch_*.tsv"):
        old.unlink()
    for b in range(0, len(ordered), BATCH):
        write_csv(data / "labels" / "tasks" / f"batch_{b // BATCH + 1:02d}.tsv", TASK_FIELDS, ordered[b:b + BATCH], "\t")
    write_csv(data / "labels" / "task_index.tsv", ["id", "query_id", "row_id"], ordered, "\t")
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    meta = {"commit": commit, "enzymes": len(sample), "label_tasks": len(ordered),
            "queries": sum(x["policy"] == "C" for x in lines),
            "status": {p: dict(collections.Counter(x["status"] for x in lines if x["policy"] == p))
                       for p in POLICIES},
            "refusal_source": {p: dict(collections.Counter(
                x.get("c_source", "") for x in lines if x["policy"] == p and x["status"] == "refused"))
                for p in ("C", "C+", "C++")},
            "row_match": {p: dict(collections.Counter(
                x.get("c_row_match", "") for x in lines if x["policy"] == p)) for p in ("C", "C+", "C++")},
            "network": rh.NET, "failures": rh.NET_FAILURES[:20]}
    (data / "run_meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(meta, indent=1))
    return 0


# ------------------------------------------------------------------ score ---

def load_labels(data: Path, who: str) -> dict:
    index = {t["id"]: (t["query_id"], t["row_id"]) for t in read_csv(data / "labels" / "task_index.tsv", "\t")}
    given = {}
    for path in sorted((data / "labels" / f"annotator_{who}").glob("*.tsv")):
        for line in read_csv(path, "\t"):
            assert line["id"] in index and line["id"] not in given, f"{path.name}: {line['id']}"
            assert line["organism_match"] in ("yes", "no", "unsure"), line
            assert line["compound_match"] in ("same", "different", "unsure"), line
            assert line["row_status"] in STATUSES, line
            given[line["id"]] = line
    missing = set(index) - set(given)
    assert not missing, f"annotator {who}: {len(missing)} tasks without a label"
    return {pair: given[t] for t, pair in index.items()}


def is_error(label: dict) -> bool:
    """Wrong answer: PROTOCOL.md, Labels. `allele` is this benchmark's addition."""
    return (label["organism_match"] == "no" or label["compound_match"] == "different"
            or label["row_status"] in WRONG_STATUSES)


is_usable = kb.is_usable


def is_unsure(label: dict) -> bool:
    return "unsure" in (label["organism_match"], label["compound_match"], label["row_status"])


def as_usable(label: dict, status: str) -> dict:
    return dict(label, row_status="usable") if label["row_status"] == status else label


#: Caterva's own notes that a row is not the plain enzyme's (fallback_logic
#: ._row_notes). An error of row status beside one of these was disclosed.
DISCLOSED = re.compile(r"not the native enzyme|measured a mutant enzyme|present, an inhibitor or effector"
                       r"|measured the phosphorylated form|tagged construct|fusion|truncat")


def undisclosed(label: dict, notes: str) -> bool:
    if not is_error(label):
        return False
    of_the_row_only = label["organism_match"] != "no" and label["compound_match"] != "different"
    return not (of_the_row_only and DISCLOSED.search(notes))


def summary(lines: list[dict], judge_error, judge_usable, enzymes: list[str], draws: np.ndarray) -> dict:
    """judge_*(query_id, row_id) -> bool. Everything is per query asked unless named otherwise."""
    at = {e: i for i, e in enumerate(enzymes)}
    ec = {x["query_id"]: x["ec"] for x in lines}
    row = {(x["query_id"], x["policy"]): x["row_id"] for x in lines}
    ids = sorted(ec)
    odd = [x for x in lines if x["status"] not in ("answered", "refused")]

    def interval(num: dict, den: dict) -> tuple[float, list[float]]:
        table = np.zeros((len(enzymes), 2))
        for i in den:
            table[at[ec[i]]] += (num.get(i, 0), den[i])
        total = table[draws].sum(1)
        ok = total[:, 1] > 0
        ends = np.percentile(total[ok, 0] / total[ok, 1], [2.5, 97.5])
        return round(100 * table[:, 0].sum() / table[:, 1].sum(), 2), [round(100 * float(x), 2) for x in ends]

    wrong, good, out = {}, {}, {"queries": len(ids), "neither_answered_nor_refused": len(odd), "policies": {}}
    for p in POLICIES:
        got = [i for i in ids if row.get((i, p))]
        wrong[p] = {i: int(bool(row.get((i, p))) and judge_error(i, row[i, p])) for i in ids}
        good[p] = {i: int(bool(row.get((i, p))) and judge_usable(i, row[i, p])) for i in ids}
        block = {"answered": len(got), "wrong": sum(wrong[p].values()), "usable": sum(good[p].values())}
        for name, flags, over in (("wrong_per_query", wrong[p], ids), ("usable_per_query", good[p], ids),
                                  ("wrong_of_answered", wrong[p], got)):
            block[name], block[name + "_95"] = interval(flags, dict.fromkeys(over, 1))
        out["policies"][p] = block
    for p in RIVALS:
        both = [i for i in ids if row.get((i, "C")) and row.get((i, p))]
        # The only_* counts run over every query asked, so a query one arm
        # refused counts for the other. The _both_answered pair restricts to
        # the queries both arms answered, which is what the wrong_both_answered
        # contrast below is computed on: the two differ (B2: 93 against 77),
        # and a reader who takes the first pair for the second reads the
        # contrast wrongly. Added 2026-12-29 after a referee did exactly that.
        block = {"both_answered": len(both),
                 "only_C_wrong": sum(wrong["C"][i] > wrong[p][i] for i in ids),
                 "only_this_wrong": sum(wrong["C"][i] < wrong[p][i] for i in ids),
                 "only_C_wrong_both_answered": sum(wrong["C"][i] > wrong[p][i] for i in both),
                 "only_this_wrong_both_answered": sum(wrong["C"][i] < wrong[p][i] for i in both),
                 "only_C_usable": sum(good["C"][i] > good[p][i] for i in ids),
                 "only_this_usable": sum(good["C"][i] < good[p][i] for i in ids)}
        for name, flags, over in (("wrong_per_query", wrong, ids), ("usable_per_query", good, ids),
                                  ("wrong_both_answered", wrong, both)):
            diff = {i: flags["C"][i] - flags[p][i] for i in over}
            block[name], block[name + "_95"] = interval(diff, dict.fromkeys(over, 1))
        out["C_minus_" + p] = block

    # ONE FLAG AT A TIME (added 2026-12-29, post hoc, descriptive). C++ differs
    # from C in two opt-ins, so C minus C++ is their joint effect and cannot be
    # read as the variant rule's own: the altered-enzyme rule's own difference,
    # C minus C+, is part of it. C+ minus C++ holds `allow_altered` fixed and
    # moves only `allow_variants`, so it is the variant rule alone. The
    # protocol registers neither this contrast nor the enzyme counts below.
    both = [i for i in ids if row.get((i, "C+")) and row.get((i, "C++"))]
    block = {"both_answered": len(both),
             "only_C+_wrong": sum(wrong["C+"][i] > wrong["C++"][i] for i in ids),
             "only_C++_wrong": sum(wrong["C+"][i] < wrong["C++"][i] for i in ids)}
    for name, flags, over in (("wrong_per_query", wrong, ids), ("usable_per_query", good, ids),
                              ("wrong_both_answered", wrong, both)):
        diff = {i: flags["C+"][i] - flags["C++"][i] for i in over}
        block[name], block[name + "_95"] = interval(diff, dict.fromkeys(over, 1))
    out["C+_minus_C++"] = block

    # How few enzymes carry the errors, as Table 3 reports for the first
    # sample: every interval above resamples enzymes, so a rate resting on six
    # of them is a different thing from the same rate spread over sixty.
    for p in POLICIES:
        carriers = {ec[i] for i in ids if wrong[p][i]}
        worst = max((sum(1 for i in ids if wrong[p][i] and ec[i] == e), e)
                    for e in carriers) if carriers else (0, None)
        out["policies"][p]["enzymes_with_an_error"] = len(carriers)
        out["policies"][p]["errors_on_the_worst_enzyme"] = {"ec": worst[1], "errors": worst[0]}
    return out


def score(data: Path) -> int:
    everything = read_csv(data / "queries.csv")
    lines = [x for x in everything if x["kind"] == "answerable"]
    unanswerable = [x for x in everything if x["kind"] == "unanswerable"]
    enzymes = sorted({x["ec"] for x in lines})
    draws = np.random.default_rng(SEED).integers(0, len(enzymes), (DRAWS, len(enzymes)))
    lab = {w: load_labels(data, w) for w in "AB"}
    a, b = lab["A"], lab["B"]
    out = {"seed": SEED, "draws": DRAWS, "enzymes": len(enzymes),
           "primary": f"wrong answers per query asked, C minus {PRIMARY_RIVAL}, annotator A",
           "analyses": {}}
    rules = {
        "primary: annotator A": (lambda *k: is_error(a[k]), lambda *k: is_usable(a[k])),
        "annotator B": (lambda *k: is_error(b[k]), lambda *k: is_usable(b[k])),
        "wrong only if both annotators say so": (lambda *k: is_error(a[k]) and is_error(b[k]),
                                                 lambda *k: is_usable(a[k]) and is_usable(b[k])),
        "A, unsure or computed counted as wrong": (
            lambda *k: is_error(a[k]) or is_unsure(a[k]) or a[k]["row_status"] == "computed", lambda *k: is_usable(a[k])),
        "A, tagged counted as usable": (
            lambda *k: is_error(as_usable(a[k], "tagged")), lambda *k: is_usable(as_usable(a[k], "tagged"))),
        "A, natural alleles counted as usable": (
            lambda *k: is_error(as_usable(a[k], "allele")), lambda *k: is_usable(as_usable(a[k], "allele"))),
        # POST HOC, added 2026-12-29 after a referee pass, registered by no
        # protocol. Section 5.7 asks the reader to discount the altered class
        # because the rule's own detector reads none of those rows; that
        # argument needs the number it implies, and the number flatters the
        # resolver, so it has to be printed rather than described.
        "A, altered assays counted as usable (post hoc)": (
            lambda *k: is_error(as_usable(a[k], "altered")), lambda *k: is_usable(as_usable(a[k], "altered"))),
    }
    for name, (error, usable) in rules.items():
        out["analyses"][name] = summary(lines, error, usable, enzymes, draws)
    # WHICH CLAUSE FIRES, AND WHETHER A ZERO IS AN IDENTITY (added 2026-12-29,
    # after a referee pass). is_error has three clauses; if two of them fire on
    # almost nothing, every arm in the table is separated by row_status alone and
    # the reader should be told. And a difference that is zero on every enzyme of
    # the observed data is zero in every resample: that is an identity, not an
    # estimate, and its interval carries no information.
    rows_labelled = sorted({(x["query_id"], x["row_id"]) for x in lines if x["row_id"]})
    out["error_predicate"] = {
        "rows_labelled": len(rows_labelled),
        "organism_no": sum(a[k]["organism_match"] == "no" for k in rows_labelled),
        "compound_different": sum(a[k]["compound_match"] == "different" for k in rows_labelled),
        "row_status_in_wrong": sum(a[k]["row_status"] in WRONG_STATUSES for k in rows_labelled),
    }
    rows_of = {(x["query_id"], x["policy"]): x["row_id"] for x in lines}
    ids = sorted({x["query_id"] for x in lines})
    out["same_row_where_both_answered"] = {}
    for p in RIVALS:
        both = [i for i in ids if rows_of.get((i, "C")) and rows_of.get((i, p))]
        out["same_row_where_both_answered"][p] = {
            "both_answered": len(both),
            "same_row": sum(rows_of[i, "C"] == rows_of[i, p] for i in both),
            "different_row": sum(rows_of[i, "C"] != rows_of[i, p] for i in both),
        }
    notes = {(x["query_id"], x["row_id"]): x["c_notes"] for x in lines if x["policy"] == "C"}
    for arm in ("C+", "C++"):
        notes.update({(x["query_id"], x["row_id"]): x["c_notes"] for x in lines if x["policy"] == arm})
    # Only Caterva writes notes. Where a filter and Caterva return the same row,
    # the filter's error is still undisclosed: judged per policy below.
    silent = {w: {p: {x["query_id"]: undisclosed(lab[w][x["query_id"], x["row_id"]],
                                                 notes.get((x["query_id"], x["row_id"]), "")
                                                 if p.startswith("C") else "")
                      for x in lines if x["policy"] == p and x["row_id"]} for p in POLICIES} for w in "AB"}
    out["undisclosed_errors"] = {}
    ec = {x["query_id"]: x["ec"] for x in lines}
    for w in "AB":
        block = {p: {"undisclosed": sum(silent[w][p].values()), "queries": len(ec)} for p in POLICIES}
        for p in RIVALS:
            table = np.zeros((len(enzymes), 2))
            for i in ec:
                table[enzymes.index(ec[i])] += (int(silent[w]["C"].get(i, False)) - int(silent[w][p].get(i, False)), 1)
            total = table[draws].sum(1)
            ends = np.percentile(100 * total[:, 0] / total[:, 1], [2.5, 97.5])
            block["C_minus_" + p] = {"points": round(100 * table[:, 0].sum() / table[:, 1].sum(), 2),
                                     "cluster_bootstrap_95": [round(float(x), 2) for x in ends]}
        out["undisclosed_errors"]["annotator " + w] = block
    # The protocol's own reading rule, applied here rather than left to prose:
    # "Refusing is said to lower (or raise) the error rate only if the interval
    # excludes 0. Otherwise the result is 'no difference shown'." The interval
    # can end exactly at 0 because the difference is a count of whole queries
    # over a count of whole queries: with 4 queries separating the arms, a
    # resample that draws none of their enzymes gives exactly 0, and enough
    # such resamples put 0 at the 97.5th percentile. That share is reported so
    # the boundary is visible and not mistaken for rounding.
    primary_wrong = {}
    for p in (PRIMARY_RIVAL,):
        at = {e: i for i, e in enumerate(enzymes)}
        ec_of = {x["query_id"]: x["ec"] for x in lines}
        row_of = {(x["query_id"], x["policy"]): x["row_id"] for x in lines}
        table = np.zeros((len(enzymes), 2))
        for i in sorted(ec_of):
            c = int(bool(row_of.get((i, "C"))) and is_error(a[i, row_of[i, "C"]]))
            r = int(bool(row_of.get((i, p))) and is_error(a[i, row_of[i, p]]))
            table[at[ec_of[i]]] += (c - r, 1)
        total = table[draws].sum(1)
        spread = 100 * total[:, 0] / total[:, 1]
        low, high = np.percentile(spread, [2.5, 97.5])
        primary_wrong = {
            "contrast": f"C minus {p}, wrong answers per query asked, annotator A",
            "points": round(100 * table[:, 0].sum() / table[:, 1].sum(), 2),
            "cluster_bootstrap_95": [round(float(low), 2), round(float(high), 2)],
            "interval_excludes_zero": bool(low > 0 or high < 0),
            "resamples_exactly_zero": round(float((spread == 0).mean()), 4),
            "reading": ("refusing lowers the error rate"
                        if high < 0 else "refusing raises the error rate"
                        if low > 0 else "no difference shown"),
        }
        # WHAT PUT 0 AT THE END OF THE INTERVAL (added 2026-12-29, after a
        # referee pass). Not the sample's size and not the effect's size: the
        # number of ENZYMES the discordant queries fall in. A resample that
        # draws none of the k carriers among n enzymes gives exactly 0, and it
        # does so with probability (1 - k/n)^n however large the effect inside
        # those enzymes is. For k = 3 of n = 80 that is 4.7%, above the 2.5%
        # the 97.5th percentile needs, so the pre-registered rule could not
        # have fired at ANY effect size; from k = 4 it is 1.7% and can. This
        # is printed so the paper cannot mis-diagnose its own null again.
        carriers = sorted({ec_of[i] for i in sorted(ec_of)
                           if int(bool(row_of.get((i, "C"))) and is_error(a[i, row_of[i, "C"]]))
                           != int(bool(row_of.get((i, p))) and is_error(a[i, row_of[i, p]]))})
        none_drawn = (1 - len(carriers) / len(enzymes)) ** len(enzymes)
        primary_wrong["clustering"] = {
            "enzymes_the_difference_falls_in": len(carriers),
            "of_enzymes": len(enzymes),
            "which_enzymes": carriers,
            "chance_a_resample_draws_none_of_them": round(float(none_drawn), 4),
            "interval_could_exclude_zero": bool(none_drawn < 0.025),
            "why": ("With this many carriers the 97.5th percentile is 0 whatever the effect size"
                    if none_drawn >= 0.025 else
                    "Enough carriers that the interval is free to exclude 0"),
        }
    out["primary_reading"] = primary_wrong
    many = [x for x in lines if int(x["matching_rows"]) > 1]
    out["analyses"]["A, queries with several matching rows"] = summary(many, *rules["primary: annotator A"], enzymes, draws)
    out["agreement"] = {
        "rows": len(a), "same_error_verdict": sum(is_error(a[k]) == is_error(b[k]) for k in a),
        "both_error": sum(is_error(a[k]) and is_error(b[k]) for k in a),
        "same_three_labels": sum(all(a[k][f] == b[k][f] for f in ("organism_match", "compound_match", "row_status")) for k in a)}
    out["error_classes_annotator_A"] = {
        p: dict(collections.Counter(
            "wrong organism" if v["organism_match"] == "no" else "wrong compound" if v["compound_match"] == "different"
            else v["row_status"] for x in lines if x["policy"] == p and x["row_id"]
            for v in [a[x["query_id"], x["row_id"]]] if is_error(v))) for p in POLICIES}
    out["unanswerable"] = {p: {"queries": sum(x["policy"] == p for x in unanswerable),
                               "answered": sum(x["policy"] == p and bool(x["row_id"]) for x in unanswerable)}
                           for p in POLICIES}
    # Outcome 7: what the rule under test actually withheld, and what C+ said.
    by = {(x["query_id"], x["policy"]): x for x in lines}
    withheld = [i for (i, p) in by if p == "C" and by[i, "C"]["status"] == "refused"
                and by[i, "C"].get("c_source") == "altered_withheld"]
    plus = [by[i, "C+"] for i in withheld]
    out["altered_withheld"] = {
        "queries": len(withheld),
        "C+_answered": sum(bool(x["row_id"]) for x in plus),
        "C+_wrong_annotator_A": sum(bool(x["row_id"]) and is_error(a[x["query_id"], x["row_id"]]) for x in plus),
        "C+_usable_annotator_A": sum(bool(x["row_id"]) and is_usable(a[x["query_id"], x["row_id"]]) for x in plus),
        "C+_status_annotator_A": dict(collections.Counter(
            a[x["query_id"], x["row_id"]]["row_status"] for x in plus if x["row_id"])),
    }
    (data / "summary.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    md = ["# Third held-out benchmark: scores", "",
          "Written by `benchmark.py score`. AI labels, no human adjudication. Percent; brackets: 95% enzyme-cluster",
          "bootstrap intervals. Rates are per query asked unless the column says otherwise.",
          f"Primary outcome: {out['primary']}.",
          "",
          f"**Primary reading, by the rule the protocol fixed: {out['primary_reading']['reading']}.** "
          f"C minus C+ is {out['primary_reading']['points']} points "
          f"({out['primary_reading']['cluster_bootstrap_95'][0]} to "
          f"{out['primary_reading']['cluster_bootstrap_95'][1]}); the interval "
          + ("excludes" if out['primary_reading']['interval_excludes_zero'] else "does not exclude")
          + " 0, and "
          f"{out['primary_reading']['resamples_exactly_zero'] * 100:.2f}% of the {out['draws']:,} resamples "
          "give exactly no difference.", ""]

    def cell(block, name):
        return f"{block[name]} [{block[name + '_95'][0]}, {block[name + '_95'][1]}]"

    for name, s in out["analyses"].items():
        md += [f"## {name} ({s['queries']} queries)", "",
               "| policy | answered | wrong | wrong per query | usable per query | wrong, of answered |", "|---|---|---|---|---|---|"]
        md += [f"| {p} | {v['answered']} | {v['wrong']} | {cell(v, 'wrong_per_query')} | {cell(v, 'usable_per_query')} | "
               f"{cell(v, 'wrong_of_answered')} |" for p, v in s["policies"].items()]
        md += ["", "| C minus | wrong per query | usable per query | wrong, both answered | only C wrong / only it wrong |",
               "|---|---|---|---|---|"]
        md += [f"| {p} | {cell(v, 'wrong_per_query')} | {cell(v, 'usable_per_query')} | {cell(v, 'wrong_both_answered')} | "
               f"{v['only_C_wrong']} / {v['only_this_wrong']} |" for p in RIVALS for v in [s["C_minus_" + p]]]
        md.append("")
    for title in ("altered_withheld", "undisclosed_errors", "agreement", "error_classes_annotator_A", "unanswerable"):
        md += [f"## {title.replace('_', ' ')}", "", "```", json.dumps(out[title], indent=1), "```", ""]
    (data / "summary.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("fetch", "run", "score"))
    ap.add_argument("--data", type=Path, default=HERE)
    ap.add_argument("--offline", action="store_true")
    args = ap.parse_args()
    return {"fetch": lambda: fetch(args.data), "run": lambda: run(args.data, args.offline),
            "score": lambda: score(args.data)}[args.step]()


if __name__ == "__main__":
    raise SystemExit(main())
