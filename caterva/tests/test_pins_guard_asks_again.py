"""One dropped connection out of 68 must not stand in for an answer.

`scripts/check_pins_resolve.py` asks PyPI whether each pinned version and
each named distribution exists. It asked once per package, so a single
transient failure made the guard print "UNAVAILABLE: could not reach PyPI
for 1 package(s)" and fail the job: antimony on 2026-12-26 and
beautifulsoup4 on 2026-12-27, on commits whose diffs touched no pin, while
every other package answered.

The guard is right to refuse to call an unverified pin a pass -- that
refusal is the point of it, and these tests hold it to that. What they add
is that it asks again first, and that it does not ask again when PyPI has
already given a definitive answer.
"""
from __future__ import annotations

import importlib.util
import json
import urllib.error
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture()
def guard():
    spec = importlib.util.spec_from_file_location(
        "check_pins_resolve", ROOT / "scripts" / "check_pins_resolve.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class _Answer:
    """What urlopen returns: a context manager json.load can read."""

    def __init__(self, payload: dict) -> None:
        self._text = json.dumps(payload)

    def read(self) -> bytes:
        return self._text.encode("utf-8")

    def __enter__(self) -> "_Answer":
        return self

    def __exit__(self, *_: object) -> None:
        return None


def _asking(guard, monkeypatch, answers: list):
    """Serve `answers` in order; raise each that is an exception. Counts calls."""
    calls: list[str] = []
    waits: list[float] = []

    def fake_urlopen(url, timeout=None):  # noqa: ANN001, ARG001
        calls.append(url)
        answer = answers[len(calls) - 1]
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(guard.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(guard.time, "sleep", lambda s: waits.append(s))
    return calls, waits


def test_a_blip_then_an_answer_is_an_answer(guard, monkeypatch):
    calls, waits = _asking(guard, monkeypatch, [
        TimeoutError("connection reset"),
        _Answer({"releases": {"4.13.6": [{"filename": "x.whl"}]}}),
    ])
    assert guard.released_versions("beautifulsoup4") == {"4.13.6"}
    assert len(calls) == 2, "it asked again after the blip"
    assert waits == [guard.PYPI_BACKOFF_S[0]], "and waited before asking"


def test_a_package_that_never_answers_is_still_unreachable(guard, monkeypatch):
    calls, _ = _asking(guard, monkeypatch, [TimeoutError("down")] * guard.PYPI_ATTEMPTS)
    # None is what makes the guard print UNAVAILABLE and fail. Retrying must
    # not turn "could not ask" into a pass.
    assert guard.released_versions("antimony") is None
    assert len(calls) == guard.PYPI_ATTEMPTS


def test_a_404_is_an_answer_and_is_not_asked_again(guard, monkeypatch):
    gone = urllib.error.HTTPError("u", 404, "Not Found", {}, None)  # type: ignore[arg-type]
    calls, waits = _asking(guard, monkeypatch, [gone])
    # An empty set, not None: the name has no releases, which the guard
    # reports as a phantom distribution rather than as a network failure.
    assert guard.released_versions("no-such-distribution-at-all") == set()
    assert len(calls) == 1 and waits == []


def test_a_definitive_refusal_is_not_asked_again(guard, monkeypatch):
    refused = urllib.error.HTTPError("u", 403, "Forbidden", {}, None)  # type: ignore[arg-type]
    calls, _ = _asking(guard, monkeypatch, [refused])
    assert guard.released_versions("anything") is None
    assert len(calls) == 1, "403 will say the same thing four times"


def test_a_server_that_says_not_now_is_asked_again(guard, monkeypatch):
    busy = urllib.error.HTTPError("u", 503, "Service Unavailable", {}, None)  # type: ignore[arg-type]
    calls, _ = _asking(guard, monkeypatch, [
        busy, _Answer({"releases": {"1.0": [{"filename": "x.tar.gz"}]}}),
    ])
    assert guard.released_versions("whatever") == {"1.0"}
    assert len(calls) == 2


def test_a_version_with_no_files_is_not_a_release(guard, monkeypatch):
    # Unchanged by the retry, and worth holding: a reserved or yanked
    # version key with an empty file list is not something you can install.
    _asking(guard, monkeypatch, [
        _Answer({"releases": {"1.0": [], "2.0": [{"filename": "x.whl"}]}}),
    ])
    assert guard.released_versions("p") == {"2.0"}
