#!/usr/bin/env python3
"""
run_ablation.py -- the guard-ablation experiment.

WHAT THIS MEASURES, AND ALL IT MEASURES
---------------------------------------
Each file in docs/mutations/adr-*.json records, for one ADR, a list of source
mutations ("turn this guard off") and the test command that is supposed to
notice. This script re-runs every one of them through the functions of
scripts/mutate.py and tabulates the result.

The quantity it produces is therefore:

    "with guard X removed from the source, does the repository's own test
     command, run on the repository's own development fixtures, fail?"

It is a statement about the TEST SUITE's sensitivity to the removal of each
guard. It is not a measurement of how often a guard fires on real literature,
of how many wrong kinetic constants a guard prevents, or of the accuracy of
anything. A "caught" row means the tests detect the removal; a "not caught"
row means they do not. Nothing else follows from either.

HOW A MUTATION IS JUDGED
------------------------
The verdict logic is scripts/mutate.py's own `apply_one` -- imported, not
re-implemented -- so the discipline of ADR 0069 holds here unchanged: the
patch must match exactly once, the file must change on disk, the suite must
actually execute tests, and the file must be restored byte-for-byte. The only
thing replaced is the subprocess call, so that (a) a timed-out runner has its
whole process group killed rather than just the shell, and (b) the pass/fail
counts of the mutated run can be recorded alongside the verdict.

The harness's three states are mapped onto four reported verdicts:

    caught               the harness said "caught"
    not_caught           the harness said "not caught"
    patch_did_not_apply  the search string occurs 0 or >1 times, or replacing
                         it changes nothing: the set file has gone stale
                         against the source. Nothing was mutated.
    error                anything else the harness could not establish: the
                         baseline was not green, the mutated suite did not run
                         a single test, a guard script crashed, a timeout.

Only the first two are evidence about the tests.

OUTPUTS (all under paper/results/)
----------------------------------
    ablation.json        everything: environment, per-set baseline, per-mutation rows
    ablation.csv         one row per mutation
    ablation_summary.md  totals, and a table by error class (the hand-made
                         mapping in paper/experiments/ablation_classes.tsv)

USAGE
-----
    python paper/experiments/run_ablation.py              # run / resume everything
    python paper/experiments/run_ablation.py --sets 0029  # only sets whose name contains 0029
    python paper/experiments/run_ablation.py --summarize  # rebuild csv + summary from ablation.json
    python paper/experiments/run_ablation.py --force      # ignore earlier results

It is resumable: ablation.json is rewritten after every mutation, and a
mutation already recorded there is skipped on the next run. Sets run strictly
in sequence and one mutation at a time; two mutations are never in the tree
together. After every mutation `git status --porcelain` must be empty apart
from paper/ -- if it is not, the run stops rather than continue on a dirty tree.
"""
from __future__ import annotations

import argparse
import csv
import datetime as _dt
import importlib.util
import json
import os
import platform
import re
import signal
import subprocess
import sys
import time
from collections import Counter, OrderedDict
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent.parent
SETS_DIR = REPO_ROOT / "docs" / "mutations"
RESULTS_DIR = REPO_ROOT / "paper" / "results"
JSON_OUT = RESULTS_DIR / "ablation.json"
CSV_OUT = RESULTS_DIR / "ablation.csv"
SUMMARY_OUT = RESULTS_DIR / "ablation_summary.md"
CLASSES_TSV = HERE / "ablation_classes.tsv"
OVERRIDES_JSON = HERE / "ablation_env_overrides.json"

SCHEMA_VERSION = 1

CSV_FIELDS = [
    "set_file", "adr", "mutation_id", "description", "file_mutated",
    "error_class",
    "find_occurrences", "patch_applied", "verdict", "harness_state",
    "tests_failed", "tests_passed", "tests_total", "tests_skipped", "exit_code",
    "runtime_s", "tree_clean_after", "verdict_mode",
    "baseline_green", "baseline_tests_failed", "baseline_tests_passed",
    "baseline_tests_total", "baseline_exit_code", "baseline_runtime_s",
    "claimed_in_set_file", "detail", "test_command", "test_command_adapted",
]


# --------------------------------------------------------------------------
# scripts/mutate.py, imported as a library
# --------------------------------------------------------------------------

def load_mutate():
    spec = importlib.util.spec_from_file_location("caterva_mutate", REPO_ROOT / "scripts" / "mutate.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["caterva_mutate"] = module
    spec.loader.exec_module(module)
    if module.REPO_ROOT.resolve() != REPO_ROOT.resolve():
        raise SystemExit(f"mutate.py resolved a different repository root: {module.REPO_ROOT}")
    return module


class Recorder:
    """Replaces mutate.run_suite, keeping what the last invocation did."""

    def __init__(self, mutate, env: dict, python: str):
        self.mutate = mutate
        self.env = env
        self.python = python
        self.last = None            # SuiteRun | None
        self.last_seconds = None
        self.last_command = None
        self.calls = 0

    def adapt(self, command: str) -> str:
        """The command as actually executed.

        One set file names `./.venv/bin/python`, a path that exists in the
        main checkout but not in a git worktree of it. That is the only
        rewrite made, and the rewritten command is what gets recorded.
        """
        if "./.venv/bin/python" in command and not (REPO_ROOT / ".venv" / "bin" / "python").exists():
            command = command.replace("./.venv/bin/python", self.python)
        command, _note = self.mutate.without_cache(command)
        return command

    def __call__(self, command: str, timeout: int):
        command = self.adapt(command)
        self.calls += 1
        self.last = None
        self.last_command = command
        start = time.monotonic()
        proc = subprocess.Popen(
            command, shell=True, cwd=str(REPO_ROOT), env=self.env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            errors="replace", start_new_session=True,
        )
        try:
            out, _ = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            # Kill the whole group: `npx jest` leaves workers behind if only
            # the shell dies, and they would keep reading a file we are
            # about to restore.
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.communicate()
            self.last_seconds = time.monotonic() - start
            raise
        self.last_seconds = time.monotonic() - start
        self.last = self.mutate.SuiteRun(exit_code=proc.returncode, raw_output=out or "")
        return self.last


# --------------------------------------------------------------------------
# Counting what a runner reported
# --------------------------------------------------------------------------
# mutate.py decides the verdict. These counts are only reported next to it.
# Its own `tests_run` is the FIRST number its pattern meets, which for a
# pytest line like "1 failed, 22 passed" is 22, not 23 -- fine for "did the
# suite run", not fine for a table. So the summary lines are parsed in full
# here. A command made of several runners chained with && prints several
# summary lines; they are summed.

_PYTEST_LINE = re.compile(r"^=*\s*((?:\d+ [a-z]+(?:, )?)+) in [0-9.]+s", re.MULTILINE)
_JEST_LINE = re.compile(r"^Tests:\s+(.*?\d+ total)\s*$", re.MULTILINE)
_VITEST_LINE = re.compile(r"^\s*Tests\s+(.*?)\((\d+)\)\s*$", re.MULTILINE)


def count_tests(output: str) -> dict:
    """{'failed','passed','total'} as ints, or all None if no runner summary."""
    failed = passed = total = 0
    seen = False
    for m in _PYTEST_LINE.finditer(output):
        parts = dict((k, int(n)) for n, k in re.findall(r"(\d+) ([a-z]+)", m.group(1)))
        if not ({"passed", "failed", "error", "errors"} & set(parts)):
            continue
        seen = True
        f = parts.get("failed", 0) + parts.get("error", 0) + parts.get("errors", 0)
        p = parts.get("passed", 0)
        failed += f
        passed += p
        total += f + p
    for m in _JEST_LINE.finditer(output):
        seen = True
        parts = dict((k, int(n)) for n, k in re.findall(r"(\d+) ([a-z]+)", m.group(1)))
        failed += parts.get("failed", 0)
        passed += parts.get("passed", 0)
        total += parts.get("total", 0)
    for m in _VITEST_LINE.finditer(output):
        seen = True
        parts = dict((k, int(n)) for n, k in re.findall(r"(\d+) ([a-z]+)", m.group(1)))
        failed += parts.get("failed", 0)
        passed += parts.get("passed", 0)
        total += int(m.group(2))
    if not seen:
        return {"failed": None, "passed": None, "total": None}
    return {"failed": failed, "passed": passed, "total": total}


def count_skipped(output: str) -> int | None:
    """Tests a runner reported as skipped, summed over its summary lines.

    Kept apart from count_tests because it matters in one situation only: a
    mutated run in which nothing failed because the test that would have
    failed skipped itself. That is still "not caught", and worth seeing.
    """
    lines = [m.group(0) for rx in (_PYTEST_LINE, _JEST_LINE, _VITEST_LINE) for m in rx.finditer(output)]
    if not lines:
        return None
    return sum(int(n) for line in lines for n in re.findall(r"(\d+) skipped", line))


def tail(text: str, lines: int = 25, chars: int = 3000) -> str:
    return "\n".join(text.splitlines()[-lines:])[-chars:]


# --------------------------------------------------------------------------
# The tree must be clean
# --------------------------------------------------------------------------

def dirty_paths() -> list[str]:
    """Paths git reports as changed or untracked, other than this experiment's own."""
    out = subprocess.run(
        ["git", "status", "--porcelain", "--untracked-files=all"],
        cwd=str(REPO_ROOT), capture_output=True, text=True, check=True,
    ).stdout
    dirty = []
    for line in out.splitlines():
        path = line[3:].strip().strip('"')
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        if path.startswith("paper/"):
            continue
        dirty.append(line)
    return dirty


# --------------------------------------------------------------------------
# Reading the set files
# --------------------------------------------------------------------------

def adr_numbers(name: str) -> str:
    """'adr-0033-0035-pool-level.json' -> '0033+0035'."""
    m = re.match(r"adr-((?:\d{4}-)+)", name)
    return "+".join(re.findall(r"\d{4}", m.group(1))) if m else ""


def load_sets(filters: list[str] | None) -> list[dict]:
    sets = []
    for path in sorted(SETS_DIR.glob("adr-*.json")):
        if filters and not any(f in path.name for f in filters):
            continue
        spec = json.loads(path.read_text(encoding="utf-8"))
        sets.append({
            "set_file": str(path.relative_to(REPO_ROOT)),
            "name": path.name,
            "adr": adr_numbers(path.name),
            "test": spec.get("test"),
            "verdict_mode": spec.get("verdict", "test_count"),
            "reproduced_by": spec.get("reproduced_by"),
            "mutations": spec.get("mutations", []),
        })
    return sets


def mutation_key(set_file: str, index: int, mutation: dict) -> str:
    # The index is part of the key so a set that reused an id would still
    # get one row per mutation rather than one silently overwriting another.
    return f"{set_file}::{index}::{mutation.get('id', '?')}"


# --------------------------------------------------------------------------
# Environment
# --------------------------------------------------------------------------

def build_env(python: str, deny_proxy_url: str | None = None) -> dict:
    """PATH so `python3` is the project interpreter; PYTHONPATH so `import
    caterva` is THIS tree.

    The project venv has caterva installed editable from the main checkout.
    Run from a git worktree, a test started with `cd caterva && python3 -m
    pytest ...` would otherwise import the main checkout's package and never
    see a mutation made here -- a false "not caught" of exactly the kind
    ADR 0069 is about. PYTHONPATH puts this tree first; `provenance_check`
    below proves it did.
    """
    env = dict(os.environ)
    env["PATH"] = str(Path(python).parent) + os.pathsep + env.get("PATH", "")
    env["PYTHONPATH"] = str(REPO_ROOT) + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["NO_COLOR"] = "1"
    env["FORCE_COLOR"] = "0"
    if deny_proxy_url:
        for name in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
            env[name] = deny_proxy_url
        env["NO_PROXY"] = env["no_proxy"] = "localhost,127.0.0.1,::1"
    return env


class DenyProxy:
    """A local HTTP proxy that answers 403 to everything, and counts what asked.

    Several of the suites reach for live databases (BRENDA, PubChem, NCBI,
    UniProt, Crossref) and degrade when they cannot. This experiment is about
    the development fixtures, so every test command is given this proxy: no
    request leaves the machine, and a verdict cannot depend on what a
    database happened to answer that day.

    Why a proxy that REFUSES rather than a closed port: the repository's own
    retry helper treats a refused TCP connection as transient and backs off
    for minutes, while a 403 from a proxy is final. A closed port turned a
    28-second suite into one that had not finished after ten minutes.
    """

    def __init__(self):
        import socketserver
        import threading
        hosts = self.hosts = Counter()

        class Handler(socketserver.StreamRequestHandler):
            def handle(self):
                try:
                    self.connection.settimeout(10)
                    line = self.rfile.readline(8192).decode("latin-1", "replace").split()
                    if len(line) >= 2:
                        target = line[1]
                        if "://" in target:
                            target = target.split("://", 1)[1]
                        hosts[target.split("/", 1)[0].rsplit(":", 1)[0]] += 1
                    self.wfile.write(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
                except OSError:
                    pass

        class Server(socketserver.ThreadingTCPServer):
            daemon_threads = True
            allow_reuse_address = True

        self.server = Server(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()


def provenance_check(env: dict) -> dict:
    """Where `import caterva` resolves from the three cwds the sets use."""
    found = {}
    for sub in (".", "caterva", "Tests"):
        proc = subprocess.run(
            "python3 -c \"import caterva, sys; print(caterva.__file__); print(sys.executable)\"",
            shell=True, cwd=str(REPO_ROOT / sub), env=env, capture_output=True, text=True,
        )
        lines = proc.stdout.strip().splitlines()
        found[sub] = lines[0] if lines else f"IMPORT FAILED: {tail(proc.stderr, 3)}"
        found["python_executable"] = lines[1] if len(lines) > 1 else None
    expected = str(REPO_ROOT / "caterva" / "__init__.py")
    bad = {k: v for k, v in found.items() if k != "python_executable" and v != expected}
    if bad:
        raise SystemExit(
            "REFUSING TO RUN: `import caterva` does not resolve to this tree from "
            f"every working directory the sets use.\n  expected {expected}\n  found    {bad}\n"
            "A mutation applied here would not be the code under test."
        )
    return found


def tool_versions(env: dict) -> dict:
    def run(cmd):
        try:
            p = subprocess.run(cmd, shell=True, cwd=str(REPO_ROOT), env=env,
                               capture_output=True, text=True, timeout=120)
            return (p.stdout + p.stderr).strip().splitlines()[0] if (p.stdout + p.stderr).strip() else ""
        except Exception as exc:  # noqa: BLE001 - recorded, not hidden
            return f"unavailable: {exc}"
    return {
        "python": run("python3 --version"),
        "pytest": run("python3 -m pytest --version"),
        "node": run("node --version"),
        "jest": run("npx --no-install jest --version"),
        "vitest": run("cd Science-Agent-Pipeline/artifacts/api-server && npx --no-install vitest --version"),
        "git_head": run("git rev-parse HEAD"),
        "platform": platform.platform(),
    }


# --------------------------------------------------------------------------
# State
# --------------------------------------------------------------------------

def load_state(force: bool) -> dict:
    if JSON_OUT.exists() and not force:
        state = json.loads(JSON_OUT.read_text(encoding="utf-8"))
        if state.get("schema_version") == SCHEMA_VERSION:
            return state
    return {"schema_version": SCHEMA_VERSION, "sets": {}, "rows": {}, "invocations": []}


def save_state(state: dict) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    tmp = JSON_OUT.with_suffix(".json.tmp")
    # Absolute paths of this checkout appear in runner output and tracebacks.
    # They are noise to a reader and differ on every machine, so the record
    # says <repo> instead.
    text = json.dumps(state, indent=1, ensure_ascii=False).replace(str(REPO_ROOT), "<repo>")
    tmp.write_text(text + "\n", encoding="utf-8")
    os.replace(tmp, JSON_OUT)


# --------------------------------------------------------------------------
# Running
# --------------------------------------------------------------------------

def run_baseline(mutate, recorder: Recorder, spec: dict, timeout: int) -> dict:
    """The set's test command on unmutated source, judged as mutate.py judges it."""
    command = spec["test"]
    mode = spec["verdict_mode"]
    record = {
        "test_command": command, "verdict_mode": mode, "green": False,
        "reason": "", "exit_code": None, "tests_failed": None,
        "tests_passed": None, "tests_total": None, "runtime_s": None,
        "timed_out": False, "output_tail": "",
    }
    try:
        run = recorder(command, timeout)
    except subprocess.TimeoutExpired:
        record.update(timed_out=True, runtime_s=round(recorder.last_seconds, 2),
                      reason=f"baseline timed out after {timeout}s")
        return record
    counts = count_tests(run.output)
    record.update(
        test_command_as_run=recorder.last_command,
        exit_code=run.exit_code, runtime_s=round(recorder.last_seconds, 2),
        tests_failed=counts["failed"], tests_passed=counts["passed"],
        tests_total=counts["total"], output_tail=tail(run.output, 12, 1500),
    )
    # The same conditions as mutate.establish_baseline, without its exit().
    if mode == "exit_code":
        crash = mutate.looks_like_a_crash(run.output)
        if crash:
            record["reason"] = f"baseline command crashed ({crash!r})"
        elif run.exit_code != 0:
            record["reason"] = f"baseline guard exited {run.exit_code}"
        elif not run.output.strip():
            record["reason"] = "baseline guard printed nothing"
        else:
            record["green"] = True
    else:
        if not run.ran:
            record["reason"] = "baseline suite did not execute any tests"
        elif run.failures > 0:
            record["reason"] = f"baseline suite has {run.failures} failing test(s)"
        else:
            record["green"] = True
            if run.exit_code != 0:
                # mutate.py does not look at the exit code in test_count
                # mode. Recorded so a reader can see it, not acted on.
                record["reason"] = f"note: runner exited {run.exit_code} although no test failed"
    return record


def run_mutation(mutate, recorder: Recorder, spec: dict, index: int, mutation: dict,
                 baseline: dict, timeout: int) -> dict:
    rel = mutation["file"]
    path = REPO_ROOT / rel
    row = {
        "set_file": spec["set_file"], "adr": spec["adr"],
        "mutation_id": mutation.get("id", "?"), "index_in_set": index,
        "description": mutation.get("description") or mutation.get("_claim", ""), "file_mutated": rel,
        "find_occurrences": None, "patch_applied": False,
        "verdict": "error", "harness_state": None, "detail": "",
        "tests_failed": None, "tests_passed": None, "tests_total": None,
        "exit_code": None, "runtime_s": 0.0, "timed_out": False,
        "tree_clean_after": None, "verdict_mode": spec["verdict_mode"],
        "test_command": spec["test"],
        "test_command_adapted": spec.get("adapted", ""),
        "claimed_in_set_file": mutation.get("_claimed", ""),
        "output_tail": "",
    }

    if not baseline["green"]:
        row["detail"] = f"not mutated: {baseline['reason']}. A mutation judged against a baseline that is not green says nothing."
        if path.exists():
            row["find_occurrences"] = path.read_bytes().decode("utf-8", "replace").count(mutation["find"])
        row["tree_clean_after"] = not dirty_paths()
        return row

    if not path.is_file():
        row.update(verdict="patch_did_not_apply", find_occurrences=0,
                   detail=f"the file {rel} does not exist, so nothing was mutated.")
        row["tree_clean_after"] = not dirty_paths()
        return row

    source = path.read_bytes().decode("utf-8")
    row["find_occurrences"] = source.count(mutation["find"])
    will_apply = (row["find_occurrences"] == 1
                  and source.replace(mutation["find"], mutation["replace"], 1) != source)

    calls_before = recorder.calls
    recorder.last = None
    start = time.monotonic()
    try:
        verdict = mutate.apply_one(
            mutation_id=row["mutation_id"], description=row["description"],
            file_path=path, find=mutation["find"], replace=mutation["replace"],
            test_command=spec["test"], timeout=timeout, baseline=None,
            verdict_mode=spec["verdict_mode"],
        )
        row["harness_state"] = verdict.state
        row["detail"] = verdict.detail
    except subprocess.TimeoutExpired:
        row["timed_out"] = True
        row["harness_state"] = "indeterminate"
        row["detail"] = (f"the test command did not finish within {timeout}s with the mutation "
                         "applied and was killed. The file was restored. No verdict.")
    row["runtime_s"] = round(time.monotonic() - start, 2)
    suite_ran = recorder.calls > calls_before
    row["patch_applied"] = bool(will_apply and suite_ran)

    if recorder.last is not None and suite_ran:
        counts = count_tests(recorder.last.output)
        row.update(tests_failed=counts["failed"], tests_passed=counts["passed"],
                   tests_total=counts["total"], exit_code=recorder.last.exit_code,
                   output_tail=tail(recorder.last.output))

    if row["harness_state"] == "caught":
        row["verdict"] = "caught"
    elif row["harness_state"] == "not_caught":
        row["verdict"] = "not_caught"
    elif not will_apply:
        row["verdict"] = "patch_did_not_apply"
    else:
        row["verdict"] = "error"

    # Belt and braces on top of mutate.py's own digest check.
    if path.read_bytes().decode("utf-8") != source:
        raise SystemExit(f"RESTORE FAILED for {rel}: the mutation is still in the tree. Stopping.")
    dirty = dirty_paths()
    row["tree_clean_after"] = not dirty
    if dirty:
        # The mutated file is back (checked above), so anything dirty now was
        # written by the TEST RUN -- e.g. a mutated `--write` mode that the
        # suite exercises against the real documents. The tree was verified
        # clean before this mutation, so reverting tracked files to HEAD
        # loses nothing. An untracked file is not ours to delete: stop.
        row["dirty_paths"] = dirty
        tracked = [line[3:].strip().strip('"') for line in dirty if line[:2] in (" M", "M ", "MM")]
        if len(tracked) == len(dirty):
            subprocess.run(["git", "checkout", "--", *tracked], cwd=str(REPO_ROOT), check=True)
            row["side_effects_reverted"] = not dirty_paths()
        else:
            row["side_effects_reverted"] = False
    return row


# --------------------------------------------------------------------------
# Reporting
# --------------------------------------------------------------------------

def load_classes() -> dict:
    """{(set file name, mutation id): (class, justification)} from the hand-made TSV."""
    classes = {}
    if not CLASSES_TSV.exists():
        return classes
    with CLASSES_TSV.open(encoding="utf-8", newline="") as handle:
        rows = [line for line in handle if line.strip() and not line.startswith("#")]
    for rec in csv.DictReader(rows, delimiter="\t"):
        classes[(rec["set_file"], rec["mutation_id"])] = (rec["error_class"], rec["justification"])
    return classes


def load_class_labels() -> "OrderedDict[str, str]":
    """slug -> readable label, from the '#class' lines of the TSV, in file order."""
    labels: "OrderedDict[str, str]" = OrderedDict()
    if CLASSES_TSV.exists():
        for line in CLASSES_TSV.read_text(encoding="utf-8").splitlines():
            if line.startswith("#class\t"):
                _, slug, label = line.split("\t", 2)
                labels[slug] = label
    return labels


def ordered_rows(state: dict, sets: list[dict]) -> list[dict]:
    rows = []
    for spec in sets:
        for index, mutation in enumerate(spec["mutations"]):
            row = state["rows"].get(mutation_key(spec["set_file"], index, mutation))
            if row is not None:
                rows.append(row)
    return rows


def write_csv(state: dict, sets: list[dict], classes: dict) -> None:
    with CSV_OUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for row in ordered_rows(state, sets):
            base = state["sets"].get(row["set_file"], {}).get("baseline", {})
            out = dict(row)
            out["tests_skipped"] = count_skipped(row.get("output_tail") or "")
            out["error_class"] = classes.get((Path(row["set_file"]).name, row["mutation_id"]), ("UNCLASSIFIED", ""))[0]
            out["detail"] = " ".join(str(row.get("detail", "")).split())
            out["description"] = " ".join(str(row.get("description", "")).split())
            out.update(
                baseline_green=base.get("green"), baseline_tests_failed=base.get("tests_failed"),
                baseline_tests_passed=base.get("tests_passed"), baseline_tests_total=base.get("tests_total"),
                baseline_exit_code=base.get("exit_code"), baseline_runtime_s=base.get("runtime_s"),
            )
            writer.writerow({k: ("" if out.get(k) is None else out.get(k)) for k in CSV_FIELDS})


VERDICTS = ["caught", "not_caught", "patch_did_not_apply", "error"]


def pct(n: int, d: int) -> str:
    return f"{100.0 * n / d:.1f}%" if d else "n/a"


def write_summary(state: dict, sets: list[dict], classes: dict) -> dict:
    rows = ordered_rows(state, sets)
    expected = sum(len(s["mutations"]) for s in sets)
    totals = Counter(r["verdict"] for r in rows)
    applied = sum(1 for r in rows if r["patch_applied"])
    judged = totals["caught"] + totals["not_caught"]
    baselines = [state["sets"].get(s["set_file"], {}).get("baseline") for s in sets]
    sets_run = [b for b in baselines if b]
    sets_with_mutations = [s for s in sets if s["mutations"]]
    def _rec(s):
        return state["sets"].get(s["set_file"], {})
    green = sum(1 for s in sets if s["mutations"] and "baseline_strict" not in _rec(s)
                and (_rec(s).get("baseline") or {}).get("green"))
    adapted_sets = [s for s in sets if "baseline_strict" in _rec(s)
                    or any(r.get("test_command_adapted") for r in rows if r["set_file"] == s["set_file"])]
    adapted_rows = [r for r in rows if r.get("test_command_adapted")]
    unclean = [r for r in rows if r["tree_clean_after"] is False]
    unreverted = [r for r in unclean if not r.get("side_effects_reverted")]

    by_class: "OrderedDict[str, Counter]" = OrderedDict()
    for r in rows:
        cls = classes.get((Path(r["set_file"]).name, r["mutation_id"]), ("UNCLASSIFIED", ""))[0]
        by_class.setdefault(cls, Counter())[r["verdict"]] += 1
        by_class[cls]["_n"] += 1
        by_class[cls]["_applied"] += 1 if r["patch_applied"] else 0
    labels = load_class_labels()
    order = [c for c in labels if c in by_class] + sorted(c for c in by_class if c not in labels)

    L = []
    L.append("# Guard ablation: does the test suite notice when a guard is removed?")
    L.append("")
    L.append("Generated by `paper/experiments/run_ablation.py`; do not edit by hand. "
             "Every number below is computed from `paper/results/ablation.json`.")
    L.append("")
    L.append("## What this is, and what it is not")
    L.append("")
    L.append("Each row of the experiment takes one guard, removes it from the source with a "
             "recorded find/replace patch (`docs/mutations/adr-*.json`), runs the test command "
             "that set file names, and restores the source. **The only thing measured is whether "
             "the repository's own test suite, on its own development fixtures, detects the "
             "removal of each guard.** It is not a measurement of how often any guard fires on "
             "real literature, of how many wrong constants a guard prevents, or of accuracy. "
             "The mutations were written by the same project that wrote the tests, mostly at the "
             "time each guard was added, so a high caught rate is the expected outcome of that "
             "process and not independent evidence.")
    L.append("")
    L.append("## Totals")
    L.append("")
    L.append("| quantity | n |")
    L.append("|---|---:|")
    L.append(f"| set files (`docs/mutations/adr-*.json`) | {len(sets)} |")
    L.append(f"| set files with at least one mutation | {len(sets_with_mutations)} |")
    L.append(f"| set files whose baseline was run | {len(sets_run)} |")
    L.append(f"| sets with mutations whose unmodified test command was green on unmutated source | {green} |")
    L.append(f"| sets with at least one mutation judged with an adapted command or environment (see below) | {len(adapted_sets)} |")
    L.append(f"| mutations judged with an adapted command or environment | {len(adapted_rows)} |")
    L.append(f"| mutations recorded in the set files | {expected} |")
    L.append(f"| mutations with a result row | {len(rows)} |")
    L.append(f"| patch applied (source changed and the test command was run) | {applied} |")
    L.append(f"| caught | {totals['caught']} |")
    L.append(f"| not caught | {totals['not_caught']} |")
    L.append(f"| patch did not apply (stale set file; nothing mutated) | {totals['patch_did_not_apply']} |")
    L.append(f"| error / no verdict (baseline not green, suite did not run, crash, timeout) | {totals['error']} |")
    L.append(f"| caught, as a share of mutations with a verdict (caught + not caught = {judged}) | {pct(totals['caught'], judged)} |")
    L.append(f"| caught, as a share of all recorded mutations ({expected}) | {pct(totals['caught'], expected)} |")
    L.append(f"| mutations whose test run itself modified tracked files (reverted with `git checkout`, see below) | {len(unclean)} |")
    L.append(f"| mutations after which the tree could not be restored | {len(unreverted)} |")
    L.append("")
    if len(rows) != expected:
        L.append(f"**INCOMPLETE RUN: {expected - len(rows)} mutation(s) have no result row yet.**")
        L.append("")
    L.append("## By error class")
    L.append("")
    L.append("The class of each mutation was assigned by hand, one row at a time, in "
             "`paper/experiments/ablation_classes.tsv` (one-line justification per row). The "
             "classes describe *what kind of mistake the removed guard exists to stop*, in terms "
             "a reader of enzyme-kinetics literature would recognise; the last classes are not "
             "kinetics errors at all and are kept separate so they do not inflate the others.")
    L.append("")
    L.append("| error class | mutations | applied | caught | not caught | patch did not apply | error | caught / (caught + not caught) |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for cls in order:
        c = by_class[cls]
        j = c["caught"] + c["not_caught"]
        L.append(f"| {labels.get(cls, cls)} (`{cls}`) | {c['_n']} | {c['_applied']} | {c['caught']} | {c['not_caught']} | "
                 f"{c['patch_did_not_apply']} | {c['error']} | {c['caught']}/{j} |")
    j = totals["caught"] + totals["not_caught"]
    L.append(f"| **all** | **{len(rows)}** | **{applied}** | **{totals['caught']}** | **{totals['not_caught']}** | "
             f"**{totals['patch_did_not_apply']}** | **{totals['error']}** | **{totals['caught']}/{j}** |")
    L.append("")

    def listing(title: str, verdict: str, note: str) -> None:
        chosen = [r for r in rows if r["verdict"] == verdict]
        L.append(f"## {title} ({len(chosen)})")
        L.append("")
        if not chosen:
            L.append("None.")
            L.append("")
            return
        L.append(note)
        L.append("")
        L.append("| set | id | class | file | description | what the set file itself claims | detail |")
        L.append("|---|---|---|---|---|---|---|")
        for r in chosen:
            cls = classes.get((Path(r["set_file"]).name, r["mutation_id"]), ("UNCLASSIFIED", ""))[0]
            desc = " ".join(str(r["description"]).split()).replace("|", "\\|")
            det = " ".join(str(r["detail"]).split()).replace("|", "\\|")
            if len(det) > 220:
                det = det[:217] + "..."
            claim = " ".join(str(r.get("claimed_in_set_file") or "(none recorded)").split()).replace("|", "\\|")
            if len(claim) > 160:
                claim = claim[:157] + "..."
            L.append(f"| {Path(r['set_file']).name} | {r['mutation_id']} | {cls} | `{r['file_mutated']}` | {desc} | {claim} | {det} |")
        L.append("")

    listing("Not caught", "not_caught",
            "The patch applied, the suite ran, and every test passed with the guard removed.")
    listing("Patch did not apply", "patch_did_not_apply",
            "The set file no longer matches the source. Nothing was mutated; these say nothing about the tests.")
    listing("Error / no verdict", "error",
            "The harness could not establish a verdict. These are not 'not caught'.")

    L.append(f"## Mutated test runs that wrote to the working tree ({len(unclean)})")
    L.append("")
    if unclean:
        L.append("For these, the mutated source file was restored byte-for-byte as usual, but the test "
                 "command, running the mutated code, had modified other tracked files. The runner "
                 "reverted them to HEAD before continuing.")
        L.append("")
        L.append("| set | id | verdict | files modified by the test run | reverted |")
        L.append("|---|---|---|---|---|")
        for r in unclean:
            paths = ", ".join(f"`{d[3:].strip()}`" for d in r.get("dirty_paths", []))
            L.append(f"| {Path(r['set_file']).name} | {r['mutation_id']} | {r['verdict']} | {paths} | "
                     f"{'yes' if r.get('side_effects_reverted') else 'NO'} |")
    else:
        L.append("None.")
    L.append("")
    L.append(f"## Adapted commands and environments ({len(adapted_rows)} mutations)")
    L.append("")
    L.append("From `paper/experiments/ablation_env_overrides.json`. Everything else ran exactly the command its set file names.")
    L.append("")
    if adapted_rows:
        L.append("| set | ids | adaptation |")
        L.append("|---|---|---|")
        grouped: "OrderedDict[tuple, list]" = OrderedDict()
        for r in adapted_rows:
            grouped.setdefault((Path(r["set_file"]).name, r["test_command_adapted"]), []).append(r["mutation_id"])
        for (name, why), ids in grouped.items():
            L.append(f"| {name} | {', '.join(ids)} | {why} |")
        L.append("")
    L.append("## Baselines")
    L.append("")
    L.append("The test command of each set on unmutated source. A set whose baseline is not green is not mutated.")
    L.append("")
    L.append("| set | ADR | mode | green | failed | passed | exit | seconds | mutations | note |")
    L.append("|---|---|---|---|---:|---:|---:|---:|---:|---|")
    for s in sets:
        b = state["sets"].get(s["set_file"], {}).get("baseline")
        if not b:
            L.append(f"| {s['name']} | {s['adr']} | {s['verdict_mode']} | not run | | | | | {len(s['mutations'])} | |")
            continue
        show = lambda v: "" if v is None else v  # noqa: E731
        note = b.get("reason", "")
        strict = state["sets"][s["set_file"]].get("baseline_strict")
        if strict:
            note = (f"ADAPTED COMMAND ({b.get('adapted', '')}). The unmodified command was not green: "
                    f"{strict['reason']} (failed={strict['tests_failed']}, passed={strict['tests_passed']}). "
                    f"Appended: `{b['test_command'][len(strict['test_command']):].strip()}`")
        L.append(f"| {s['name']} | {s['adr']} | {b['verdict_mode']} | {'yes' if b['green'] else 'NO'} | "
                 f"{show(b['tests_failed'])} | {show(b['tests_passed'])} | {show(b['exit_code'])} | "
                 f"{show(b['runtime_s'])} | {len(s['mutations'])} | {note} |")
    L.append("")
    L.append("## Environment")
    L.append("")
    env = state.get("environment", {})
    for key in sorted(env.get("versions", {})):
        L.append(f"- {key}: `{env['versions'][key]}`")
    L.append(f"- per-command timeout: {env.get('timeout_s')} s")
    L.append(f"- network: {env.get('network')}")
    denied = state.get("requests_denied_by_host") or {}
    if denied:
        L.append("- outbound requests the test commands attempted and were refused locally, by host "
                 "(summed over completed invocations of this script): "
                 + ", ".join(f"{h} ({n})" for h, n in denied.items()))
    L.append(f"- `import caterva` resolved to: `{env.get('import_caterva_resolves_to', {}).get('.')}`")
    total_runtime = sum(r["runtime_s"] or 0 for r in rows) + sum((b or {}).get("runtime_s") or 0 for b in baselines)
    L.append(f"- summed runtime of all recorded test-command invocations: {total_runtime:.0f} s")
    L.append("")
    SUMMARY_OUT.write_text("\n".join(L).replace(str(REPO_ROOT), "<repo>"), encoding="utf-8")
    return {"sets": len(sets), "mutations": expected, "rows": len(rows), "applied": applied, **{v: totals[v] for v in VERDICTS}}


# --------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description="Guard-ablation experiment over docs/mutations/adr-*.json")
    parser.add_argument("--timeout", type=int, default=900, help="seconds per test-command invocation")
    parser.add_argument("--sets", nargs="*", help="only set files whose name contains one of these")
    parser.add_argument("--force", action="store_true", help="discard earlier results")
    parser.add_argument("--retry", nargs="*", default=[], choices=["error", "patch_did_not_apply", "not_caught"],
                        help="re-run rows that previously ended with these verdicts")
    parser.add_argument("--strict", action="store_true",
                        help="ignore ablation_env_overrides.json: a set whose unmodified baseline is red is not mutated")
    parser.add_argument("--redo", nargs="*", default=[], metavar="SET:ID",
                        help="re-run these rows, e.g. adr-0151:F2 (SET is a substring of the set file name)")
    parser.add_argument("--baseline-only", action="store_true", help="run each set's baseline and stop")
    parser.add_argument("--summarize", action="store_true", help="only rebuild the csv and summary")
    parser.add_argument("--allow-network", action="store_true",
                        help="leave the proxy environment alone (default: every test command gets a local proxy that answers 403)")
    parser.add_argument("--python", default=None,
                        help="project interpreter (default: .venv/bin/python here, else the interpreter running this)")
    args = parser.parse_args()

    all_sets = load_sets(None)
    sets = load_sets(args.sets)
    classes = load_classes()

    if args.summarize:
        state = load_state(False)
        save_state(state)
        write_csv(state, all_sets, classes)
        print(json.dumps(write_summary(state, all_sets, classes)))
        return 0

    python = args.python or (str(REPO_ROOT / ".venv" / "bin" / "python")
                             if (REPO_ROOT / ".venv" / "bin" / "python").exists() else sys.executable)
    deny = None if args.allow_network else DenyProxy()
    env = build_env(python, deny.url if deny else None)
    mutate = load_mutate()
    recorder = Recorder(mutate, env, python)
    mutate.run_suite = recorder
    mutate.install_signal_handlers()
    if mutate.recover_journal():
        print("A previous run was killed mid-mutation; the file was restored from the journal.")

    dirty = dirty_paths()
    if dirty:
        raise SystemExit("REFUSING TO RUN: the tree is not clean outside paper/:\n  " + "\n  ".join(dirty))

    overrides = {}
    if OVERRIDES_JSON.exists():
        overrides = {k: v for k, v in json.loads(OVERRIDES_JSON.read_text(encoding="utf-8")).items()
                     if not k.startswith("_")}

    state = load_state(args.force)
    state["environment"] = {
        "repo_root": str(REPO_ROOT),
        "import_caterva_resolves_to": provenance_check(env),
        "versions": tool_versions(env),
        "timeout_s": args.timeout,
        "pythonpath": env["PYTHONPATH"],
        "network": "as inherited" if args.allow_network else
                   "denied: HTTP(S)_PROXY points every test command at a local proxy that answers 403 to all requests",
    }
    state["invocations"].append({
        "started_utc": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
        "argv": sys.argv[1:],
    })
    save_state(state)

    for number, spec in enumerate(sets, 1):
        pending = []
        for index, mutation in enumerate(spec["mutations"]):
            key = mutation_key(spec["set_file"], index, mutation)
            old = state["rows"].get(key)
            if (old is None or old["verdict"] in args.retry
                    or (old.get("tree_clean_after") is False and not old.get("side_effects_reverted"))
                    or any(sub in spec["name"] and mid == mutation.get("id")
                           for sub, _, mid in (item.partition(":") for item in args.redo))):
                pending.append((index, mutation, key))
        have_baseline = "baseline" in state["sets"].get(spec["set_file"], {})
        print(f"[{number}/{len(sets)}] {spec['name']}: {len(spec['mutations'])} mutation(s), {len(pending)} pending", flush=True)

        if not spec["test"]:
            # ADR 0069's table is the harness's own self-test, not a set of
            # mutations. Its command is run so the row is not a blank.
            if not have_baseline and spec.get("reproduced_by"):
                fake = dict(spec, test=f"python3 {spec['reproduced_by']}", verdict_mode="exit_code")
                base = run_baseline(mutate, recorder, fake, args.timeout)
                base["reason"] = (base["reason"] + " " if base["reason"] else "") + \
                    "no mutations: this set declares `reproduced_by`, which was run instead"
                state["sets"][spec["set_file"]] = {"adr": spec["adr"], "n_mutations": 0, "baseline": base}
                save_state(state)
            continue
        if not pending and have_baseline:
            continue

        # The baseline is re-run whenever a set still has work, so a verdict
        # is never judged against a baseline from an earlier session.
        baseline = run_baseline(mutate, recorder, spec, args.timeout)
        record = {"adr": spec["adr"], "n_mutations": len(spec["mutations"]), "baseline": baseline}
        override = overrides.get(spec["name"])
        if not baseline["green"] and override and override.get("append") and not args.strict:
            # The unmodified command is red here for a reason recorded in
            # ablation_env_overrides.json. Keep that result, and judge the
            # set with the adapted command -- flagged on every row.
            record["baseline_strict"] = baseline
            spec = dict(spec, test=spec["test"] + override["append"], adapted=override["reason"])
            baseline = run_baseline(mutate, recorder, spec, args.timeout)
            baseline["adapted"] = override["reason"]
            record["baseline"] = baseline
            print(f"    unmodified baseline NOT GREEN ({record['baseline_strict']['reason']}); "
                  f"using adapted command: {override['reason']}", flush=True)
        state["sets"][spec["set_file"]] = record
        save_state(state)
        print(f"    baseline: {'green' if baseline['green'] else 'NOT GREEN'} "
              f"(failed={baseline['tests_failed']} passed={baseline['tests_passed']} exit={baseline['exit_code']} "
              f"{baseline['runtime_s']}s) {baseline['reason']}", flush=True)
        dirty = dirty_paths()
        if dirty:
            raise SystemExit("The baseline run itself left the tree dirty:\n  " + "\n  ".join(dirty))
        if args.baseline_only:
            continue

        for index, mutation, key in pending:
            per_mutation = (override or {}).get("mutations", {}).get(mutation.get("id")) if not args.strict else None
            if per_mutation:
                # This one mutation is judged in a different environment from
                # the rest of its set, for the reason the overrides file
                # gives, against a baseline taken in that same environment.
                saved_env = recorder.env
                recorder.env = {k: v for k, v in saved_env.items() if k not in per_mutation.get("unset_env", [])}
                try:
                    own_spec = dict(spec, adapted=per_mutation["reason"])
                    own_baseline = run_baseline(mutate, recorder, own_spec, args.timeout)
                    row = run_mutation(mutate, recorder, own_spec, index, mutation, own_baseline, args.timeout)
                    row["baseline_for_this_row"] = own_baseline
                    row["env_unset"] = per_mutation.get("unset_env", [])
                finally:
                    recorder.env = saved_env
            else:
                row = run_mutation(mutate, recorder, spec, index, mutation, baseline, args.timeout)
            state["rows"][key] = row
            save_state(state)
            print(f"    {row['mutation_id']:<6} {row['verdict']:<20} failed={row['tests_failed']} "
                  f"passed={row['tests_passed']} {row['runtime_s']}s", flush=True)
            if row["tree_clean_after"] is False:
                print("        the mutated test run modified tracked files: " + "; ".join(row.get("dirty_paths", []))
                      + (" -- reverted with git checkout" if row.get("side_effects_reverted") else ""), flush=True)
                if not row.get("side_effects_reverted"):
                    raise SystemExit("The tree is not clean after this mutation and could not be restored. Stopping.")

    if deny is not None:
        denied = Counter(state.get("requests_denied_by_host", {}))
        denied.update(deny.hosts)
        state["requests_denied_by_host"] = dict(sorted(denied.items()))
        save_state(state)
    write_csv(state, all_sets, classes)
    print(json.dumps(write_summary(state, all_sets, classes)))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nInterrupted. mutate.py restored the file in flight; re-run to resume.", file=sys.stderr)
        sys.exit(130)
