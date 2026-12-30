# Second held-out benchmark: protocol fixed before any page was read

The commit that adds this file, `benchmark.py` and `labels/GUIDE.md` is the
timestamp. Pages, results and labels come in later commits. The resolver tested
is the one in that commit; `run_meta.json` records the commit the run was made
at, and between the two nothing under `caterva/` and no module of `Tests/` may
differ, test files (`test_*.py`) apart.

## Why a second one

The first benchmark (`paper/heldout/`) found no difference between Caterva and a
four-word keyword filter: 17/368 wrong answers against 16/376. That comparison was
chosen after the results were known. The resolver was then changed to fix the
faults those pages showed (`CHANGELOG.md`, `Tests/test_heldout_benchmark_faults.py`),
so those pages cannot say whether it got better. New enzymes can, with the
comparison named first.

## Sample

* `paper/heldout/ranking.tsv`, the ranking of the first benchmark (sha256 of a
  salt and the EC number), from rank 201 on. The first 200 were read then.
* An EC number written in any tracked file outside `caterva/enzymes/data/` and
  `paper/` is skipped (contact during development).
* Eligible: at least 10 Km rows with a value, counted by
  `paper/heldout/page_reader.py`, which shares no code with Caterva.
* The walk stops at 80 eligible EC numbers or 450 pages read, whichever is first.
  A 404 is a page read with no rows. If a page fails four times the walk stops
  and is resumed at that page; none is skipped.

## Queries

Per EC number and quantity (Km, kcat, Ki): the distinct (organism, compound)
pairs of the page rows that have a value, ranked by sha256 as in the first
benchmark, the first 5 asked. They come from the independent page reader, not
from Caterva's parser. One unanswerable query per table, by the first
benchmark's rule.

## Policies

All rows whose organism and compound cells equal the query's are candidates.

* **B2** the first candidate.
* **B3** the first whose commentary has none of: mutant, mutation, mutated,
  variant (and their plurals).
* **B5** B3, and no substitution code, and none of: tag, tagged, fusion, fused,
  immobilised. Its words were chosen on the first benchmark's pages. So were
  Caterva's fixes, so on new pages the two are on equal terms.
* **C** Caterva, called as in the first benchmark: no cross-species value, no
  paper search.

The patterns are `RULES` in `paper/heldout/keyword_baselines.py`, unchanged.

## Labels

Every row a policy returned is labelled by two AI annotators that work apart, by
`labels/GUIDE.md`, from the row's text. They are not told which policy returned
it, and are told not to open anything else in the repository. The labels are
not adjudicated by a person, and results are provisional until they are.

A row is **wrong** if the organism does not match, the compound is different, or
its status is variant, tagged or altered. It is **usable** if organism and
compound match and its status is usable. Isozyme, computed and unsure are
neither.

## Outcomes

Primary: wrong answers per query asked, **Caterva minus B3**, answerable queries,
annotator A, 95% percentile interval over 10,000 resamples of enzymes
(seed 20261226). A refusal is not a wrong answer. Caterva is said to make fewer
(or more) errors than B3 only if the interval excludes 0. Otherwise the result is
"no difference shown".

Secondary, all reported whatever they show, without correction for multiplicity
and so not as tests:

1. the same against **B5** and B2. The B5 comparison is given wherever the
   primary result is, because B5 is the stronger rival;
2. usable answers per query asked, which a policy cannot raise by refusing;
3. errors of the queries both policies answered, the first benchmark's measure;
4. **undisclosed** errors: a wrong answer is disclosed if it is wrong only in its
   status and Caterva's own note on the row says it is not the native enzyme's, is
   a mutant's or a phosphorylated form's, or was measured with an effector (`DISCLOSED` in `benchmark.py`).
   Filters write no notes, so all their errors are undisclosed. This outcome
   rewards a thing only Caterva does and is never to be quoted without the
   primary one;
5. answers to unanswerable queries;
6. the analyses under annotator B, under both annotators, with unsure and
   computed rows counted as wrong, with tagged rows counted as usable, and on the
   queries with several matching rows.

## Precision expected

On the first benchmark's 39 enzymes, with the changed resolver and the old labels,
the interval for the primary outcome is about 1.1 points either side, and for
the B5 comparison about 2.5. With 80 enzymes expect about 0.8 and 1.7. A
difference much smaller than a point will not be shown by this sample.

On those pages, which are development data and prove nothing, B5 makes fewer errors
than Caterva: 5 against 15 of 386 queries. On 11 of the 15 BRENDA has only tagged, fused or
truncated enzyme rows; Caterva returns one and says so, B5 refuses. The same pattern is expected here. It was known before this protocol
was fixed and is the reason for outcomes 2 and 4.

## What will not be done

No query, enzyme or label is removed after results are seen, and the resolver is
not changed and re-run on this sample. An exception or an answer whose row
cannot be identified is counted and reported; a row not found on the page is
labelled from what Caterva returned. PubChem refuses the network address this
is run from, so compound names are matched without it, as in the first
benchmark; a user whose network it answers may get different answers.
