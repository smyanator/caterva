"""A freed client's address must not serve its rows to the next client.

`defaults.table_rows` memoises one parse of one page per client, keyed in
part by `id(client)`. CPython gives a new object the address of one it has
freed, so two clients that serve the same page for the same EC can share a
key -- and the second then reads the first's rows.

That is not hypothetical. On 2026-12-27 the engine suite failed in CI, and
only in CI:

    FAILED tests/test_compose_literature.py::
        test_more_substrates_than_are_named_says_how_many_more
    AssertionError: assert ('Boc-Ala-Ala-Asp-SBzl' == 'substrate-09')

"Boc-Ala-Ala-Asp-SBzl" is the stand-in substrate of
test_a_chosen_substrate_names_the_others_with_their_row_counts, two tests
earlier in the file. Both tests serve "<html/>" for EC 3.4.21.79 in Homo
sapiens through a SimpleNamespace, so the digest, EC, table and organism all
match, and the later client had been given the earlier one's address. The
same collision can happen outside tests, wherever a client is built per
request and the pages served are alike.

These tests pin the fix: an entry says which client it was parsed for, and
an entry that belongs to another client is dropped rather than read.
"""
from __future__ import annotations

import weakref
from types import SimpleNamespace

import pytest



@pytest.fixture()
def defaults():
    from caterva.compose import defaults as module
    return module


def _client(rows):
    """A brenda_client stand-in whose Km table holds `rows` substrates."""
    def km(*_args, **_kwargs):
        return [SimpleNamespace(substrate=name, organism="Homo sapiens", conditions="",
                               km_value="1.0", reference_id="1")
                for name in rows]

    return SimpleNamespace(fetch_brenda_html=lambda ec, **kw: "<html/>",
                           parse_brenda_km_html=km,
                           parse_brenda_turnover_html=lambda *a, **k: [],
                           parse_brenda_ki_html=lambda *a, **k: [])


@pytest.fixture()
def served(defaults, monkeypatch):
    """table_rows reading whichever client the test hands to `use`."""
    holder = {}
    monkeypatch.setattr(defaults, "_PARSED", {})
    monkeypatch.setattr(defaults, "_client", lambda: holder["client"])

    def use(client):
        holder["client"] = client
        return defaults.table_rows("3.4.21.79", "km", "Homo sapiens")

    return use


def test_one_clients_rows_are_memoised(defaults, served):
    first = _client(["substrate-09"])
    assert [r.compound for r in served(first)] == ["substrate-09"]
    # The memo answers the second call: the key is the same object.
    assert len(defaults._PARSED) == 1
    assert [r.compound for r in served(first)] == ["substrate-09"]


def test_an_entry_under_a_reused_address_is_not_read(defaults, served):
    """The CI failure, made to happen rather than waited for: the later
    client is given the earlier entry's exact key, as CPython's address
    reuse gives it."""
    first = _client(["Boc-Ala-Ala-Asp-SBzl"])
    served(first)
    (key,) = list(defaults._PARSED)
    second = _client(["substrate-09"])
    # Re-key the first client's entry to the second client's id. This is what
    # a freed address does, with none of the waiting.
    defaults._PARSED[(id(second),) + key[1:]] = defaults._PARSED.pop(key)
    assert [r.compound for r in served(second)] == ["substrate-09"], (
        "the second client read the first client's parse")


def test_the_stale_entry_is_dropped_not_left_to_be_hit_again(defaults, served):
    first = _client(["Boc-Ala-Ala-Asp-SBzl"])
    served(first)
    (key,) = list(defaults._PARSED)
    second = _client(["substrate-09"])
    stale = (id(second),) + key[1:]
    defaults._PARSED[stale] = defaults._PARSED.pop(key)
    # Name the content, not just the equality of two calls: comparing
    # _memo(...) with served(...) alone holds whatever the entry contains, so
    # it would pass on a memo that served the first client's rows to both.
    assert [r.compound for r in served(second)] == ["substrate-09"], (
        "the second client read the first client's parse")
    assert defaults._memo(stale, second) == tuple(served(second)), (
        "the entry under that key is now the second client's own")


def test_a_dead_clients_entry_reads_as_a_miss(defaults):
    """What the keeper is for: once the client is gone, nothing it cached
    can be trusted to be its own. A class instance, like the real client's
    module, takes a weak reference, so its entry goes when it does."""
    class Client:
        fetch_brenda_html = staticmethod(lambda ec, **kw: "<html/>")

    gone = Client()
    keeper = defaults._keeper(gone)
    key = (id(gone), "digest", "3.4.21.79", "km", "Homo sapiens")
    defaults._PARSED[key] = (keeper, ())
    try:
        del gone
        import gc
        gc.collect()
        assert keeper() is None, "a weak reference should not keep the client alive"
        assert defaults._memo(key, _client([])) is None
        assert key not in defaults._PARSED, "the stale entry is dropped"
    finally:
        defaults._PARSED.pop(key, None)


def test_a_client_that_takes_no_weak_reference_is_still_memoised(defaults):
    """types.SimpleNamespace -- which every stand-in client in the suite is --
    takes no weak reference, and neither does a slotted object. The memo must
    still work for them, so the keeper falls back to a strong reference. It
    still answers the question the memo asks: whose rows are these?"""
    for client in (SimpleNamespace(name="x"), type("Slotted", (), {"__slots__": ()})()):
        with pytest.raises(TypeError):
            weakref.ref(client)
        keeper = defaults._keeper(client)
        assert keeper() is client
        key = (id(client), "digest", "1.1.1.1", "km", None)
        defaults._PARSED[key] = (keeper, ())
        try:
            assert defaults._memo(key, client) == ()
            assert defaults._memo(key, _client([])) is None, "another client reads a miss"
        finally:
            defaults._PARSED.pop(key, None)


def test_the_every_organism_parse_is_still_filtered_for_one_organism(defaults, monkeypatch):
    """The saving the memo exists for: one parse of the whole table, then an
    organism's rows filtered from it rather than parsed again."""
    calls = []

    def km(html, ec, _names, organism, **_kwargs):
        calls.append(organism)
        return [SimpleNamespace(substrate="substrate-09", organism="Homo sapiens",
                                conditions="", km_value="1.0", reference_id="1"),
                SimpleNamespace(substrate="substrate-08", organism="Mus musculus",
                                conditions="", km_value="2.0", reference_id="2")]

    client = SimpleNamespace(fetch_brenda_html=lambda ec, **kw: "<html/>",
                             parse_brenda_km_html=km,
                             parse_brenda_turnover_html=lambda *a, **k: [],
                             parse_brenda_ki_html=lambda *a, **k: [])
    monkeypatch.setattr(defaults, "_PARSED", {})
    monkeypatch.setattr(defaults, "_client", lambda: client)
    everything = defaults.table_rows("3.4.21.79", "km", None)
    assert {r.compound for r in everything} == {"substrate-09", "substrate-08"}
    human = defaults.table_rows("3.4.21.79", "km", "Homo sapiens")
    assert [r.compound for r in human] == ["substrate-09"]
    assert calls == [None], "the organism's rows came from the every-organism parse"
