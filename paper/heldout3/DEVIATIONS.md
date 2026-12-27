# Third held-out benchmark: every departure from the protocol

Each entry says what changed, when, and what was known at the time. Nothing
here was written after a score of this sample was seen; the dates say so.

## 1. The C+ arm lost `allow_variants` (2026-12-27, before any answer on this sample)

**What the protocol said first.** The commit that fixed the protocol (`e790edd`)
defined **C+** as the resolver called with `allow_altered=True` **and**
`allow_variants=True`, and said those two opt-ins "return exactly the rows C
refuses".

**Why that was wrong.** While the pages of this sample were still being
fetched, the harness was run over the *second* benchmark's pages, which are
development data, to see how well the C+ arm reconstructs the answers the
resolver gave on 2026-12-26, before ADR 0184. It does not:

| arm, on the second benchmark's 991 queries | status differs from the 2026-12-26 run |
|---|---|
| C (today's default) | 19 answers became refusals, every one `altered_withheld` |
| C+ with both opt-ins | 13 refusals became answers, none of them ADR 0184's |

The 13 are laboratory mutants — "mutant W121L/H227I", "mutant enzyme E493A",
"isoenzyme PS1" — that the December 26 resolver refused as well, with
"measured a protein variant ...; withheld: allow_variants=False". That rule
predates ADR 0184. An arm that undoes it would have been compared against a
state Caterva was never in, and the comparison would have flattered ADR 0184:
C+ would carry errors the rule under test never caused.

**What it says now.** **C+** is `allow_altered=True` alone, which is ADR 0184's
rule and nothing else, and the primary outcome compares against it. A further
arm, **C++**, keeps both opt-ins and is reported as what a user who asks for
everything would get; it is not described as the behaviour before ADR 0184.

**What the corrected arm does.** With `allow_altered` alone, run again over
the same 991 queries, C+ reproduces the December 26 resolver's
answered-or-refused decision on **every one of them**, and returns the identical
row on 983. The 8 rows that differ are rows both arms answered: they come from
the other fixes merged from `main` (ADR 0183), not from the rule under test.
C++, with both opt-ins, flips 13 refusals to answers, as above.

| arm | answer/refuse differs | identical row |
|---|---|---|
| C | 19 of 991 | 964 of 991 |
| C+ (`allow_altered`) | 0 of 991 | 983 of 991 |
| C++ (both opt-ins) | 13 of 991 | 965 of 991 |

**What was known when this changed.** 22 pages of this sample had been
fetched and 5 were eligible. No query of this sample had been enumerated, no
answer computed, no row labelled, and no score of any kind existed for it. The
evidence for the change comes only from the second benchmark's pages, which
this repository already treats as development data.
