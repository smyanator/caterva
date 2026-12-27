# Third held-out benchmark: protocol fixed before any page was read

The commit that adds this file, `benchmark.py` and `labels/GUIDE.md` is the
timestamp. Pages, answers and labels come in later commits. The resolver tested
is the one in that commit; `run_meta.json` records the commit the run was made
at, and between the two nothing under `caterva/` and no module of `Tests/` may
differ, test files (`test_*.py`) apart.

## The one question this sample exists to answer

Since ADR 0184, a constant BRENDA holds only for an altered enzyme — tagged,
fused, truncated, chemically modified, immobilised, or a named variant — is
refused instead of returned with a note. **Whether that lowers the error rate
is not measured.** Both earlier samples were read while the fault was being
found and the rule written, so neither can answer it:

* `paper/heldout/` (39 enzymes) was used to find five resolver faults;
* `paper/heldout2/` (80 enzymes) was used to decide this rule, and its replay
  (19 of 786 answers became refusals) is development data by construction.

This sample is read once, with the comparison named below fixed first.

## Sample

* `paper/heldout/ranking.tsv`, the first benchmark's ranking of every EC number
  (sha256 of a salt and the EC number), **from rank 516 on**. Ranks 1–200 were
  read for the first benchmark and 201–515 for the second.
* An EC number written in any tracked file outside `caterva/enzymes/data/` and
  `paper/` is skipped (contact during development), and so is one already read
  for either earlier benchmark.
* Eligible: at least 10 Km rows with a value, counted by
  `paper/heldout/page_reader.py`, which shares no code with Caterva.
* The walk stops at 80 eligible EC numbers or 450 pages read, whichever comes
  first. A 404 is a page read with no rows. If a page fails four times the walk
  stops and is resumed at that page; none is skipped.

## Queries

Per EC number and quantity (Km, kcat, Ki): the distinct (organism, compound)
pairs of the page rows that have a value, ranked by sha256 as in the first two
benchmarks, the first 5 asked. They come from the independent page reader, not
from Caterva's parser. One unanswerable query per table, by the first
benchmark's rule.

## Policies

All rows whose organism and compound cells equal the query's are candidates.

* **B2** the first candidate.
* **B3** the first whose commentary has none of: mutant, mutation, mutated,
  variant (and their plurals).
* **B5** B3, and no substitution code, and none of: tag, tagged, fusion, fused,
  immobilised.
* **C** Caterva as a user gets it: no cross-species value, no paper search, no
  opt-in. A value BRENDA holds only for an altered enzyme is refused (ADR 0184).
* **C+** the same resolver, the same commit, called with `allow_altered=True`:
  the one opt-in that returns exactly the rows ADR 0184 refuses, each with its
  note. **This is the arm the primary outcome compares against, and it is a
  reconstruction, not a replay.** It is the behaviour ADR 0184 replaced,
  produced by today's code; it is not the December 24 or December 26 resolver,
  which differ in the other fixes made since (ADR 0183 and this branch's). Any
  difference it shows is therefore the difference that one flag makes, which is
  the rule under test, and not the difference a user would have seen between
  two releases. (The protocol first had `allow_variants=True` here as well;
  `DEVIATIONS.md`, 1, records why that was removed, what was known at the time,
  and that no answer on this sample existed yet. On the second benchmark's
  pages that flag returned 13 laboratory mutants the December 26 resolver had
  refused too, under a rule older than ADR 0184. With `allow_altered` alone,
  C+ reproduces that run's answer-or-refuse decision on all 991 of its queries
  and the identical row on 983, so the reconstruction is checked, not assumed.)
* **C++** the same resolver with `allow_altered=True` and
  `allow_variants=True`: every opt-in a user can pass. Reported as a secondary
  arm, and never as the behaviour before ADR 0184.

The filters' patterns are `RULES` in `paper/heldout/keyword_baselines.py`,
unchanged. Their words were chosen on the first benchmark's pages; so were
Caterva's fixes, so on new pages the two are on equal terms.

## Labels

Every row a policy returned is labelled by two AI annotators that work apart, by
`labels/GUIDE.md`, from the row's text. They are not told which policy returned
it, and are told not to open anything else in the repository. The labels are
not adjudicated by a person, and every result is provisional until they are.

A row is **wrong** if the organism does not match, the compound is different, or
its status is variant, allele, tagged or altered. It is **usable** if organism
and compound match and its status is usable. Isozyme, computed and unsure are
neither.

`allele` is new in this guide: a sequence variant the row presents as a natural
one (a polymorphism or an allele named by residues and positions, such as
"variant I22/S175"). The second benchmark had no label for it, and ten of
Caterva's forty errors there turned on it. It counts as an error in the primary
analysis, because the constant belongs to that allele rather than to the enzyme
the query asked for, and the opposite choice is reported as a named sensitivity
analysis. The decision is made here, before any page of this sample is read,
and it is a judgement, not a measurement.

## Outcomes

**Primary: wrong answers per query asked, C minus C+**, answerable queries,
annotator A, 95% percentile interval over 10,000 resamples of enzymes
(seed 20261227). A refusal is not a wrong answer. Refusing is said to lower
(or raise) the error rate only if the interval excludes 0. Otherwise the
result is "no difference shown", and that is the answer that will be written
in the paper.

Secondary, all reported whatever they show, without correction for
multiplicity and so not as tests:

1. **usable answers per query asked, C minus C+** — what refusing costs. A
   policy cannot raise this by refusing. The primary outcome is not to be
   quoted without it;
2. the same two measures against B3, B5, B2 and C++, which keeps this sample
   comparable with the first two benchmarks and shows what asking for
   everything costs;
3. errors of the queries both arms answered (the first benchmark's measure);
4. **undisclosed** errors: a wrong answer is disclosed if it is wrong only in
   its status and Caterva's own note on the row says it is not the native
   enzyme's, is a mutant's or a phosphorylated form's, or was measured with an
   effector (`DISCLOSED` in `benchmark.py`). Filters write no notes, so all
   their errors are undisclosed. This outcome rewards a thing only Caterva
   does and is never to be quoted without the primary one;
5. answers to unanswerable queries;
6. the analyses under annotator B, under both annotators, with unsure and
   computed rows counted as wrong, with tagged rows counted as usable, with
   **allele rows counted as usable**, and on the queries with several matching
   rows;
7. how many of C's refusals name an altered-enzyme row (`altered_withheld`),
   and what C+ returned for those queries, counted and labelled.

## Precision expected

The second benchmark's 80 enzymes gave an interval of about 0.8 points either
side for a C-minus-filter comparison. The C-minus-C+ comparison is paired on
the same resolver and differs on fewer queries, so the interval is expected to
be narrower, around half a point, and the two arms differ on perhaps 2 to 3
queries in a hundred. A difference much below half a point will not be shown
by this sample.

Replaying the second benchmark (development data, which prove nothing) turned
19 of 786 answers into refusals; on labels made before the rule existed, 16 of
the 19 were variant rows and 3 tagged, so the expected direction is fewer
errors for C and fewer usable answers. If the primary interval includes 0 the
honest conclusion is that the rule's benefit is smaller than this sample can
see, and that is what will be reported.

## What will not be done

No query, enzyme or label is removed after results are seen; the resolver is
not changed and re-run on this sample; the primary outcome is not swapped for
a secondary one. An exception, or an answer whose row cannot be identified, is
counted and reported; a row not found on the page is labelled from what the
policy returned. PubChem refuses the network address this is run from, so
compound names are matched without it, as in both earlier benchmarks; a user
whose network it answers may get different answers. Deviations from this
protocol are written in `DEVIATIONS.md` as they happen, before the scores are
seen where that is possible, and in any case before they are published.
