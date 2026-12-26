# Deviations from PROTOCOL.md

Each entry was written when the deviation happened, before any policy was run
on the held-out pages.

## 1. Connection errors in the first fetch pass (2026-12-24)

The protocol says to stop at "40 eligible EC numbers or 200 fetched pages" and
did not say what a failed connection counts as. The first pass of
`sample_enzymes.py --fetch` counted a failed connection as a fetched page and
moved on: of 200 attempts, 118 pages were read (25 eligible, 93 not) and 82
attempts failed (81 connection errors, one HTTP error; listed in
`fetch_errors_first_pass.tsv`). The failures were transient: the same URLs
answered when asked again minutes later.

Skipping an enzyme because the network dropped is not in the sampling rule, so
the sampler was changed to retry a failed connection up to four times and to
stop the walk, instead of skipping, if all four fail. The walk was then run
again from the top of the same ranking: pages already read are kept, the 82
that failed are fetched in rank order, and the stopping rule is applied to
pages actually read (40 eligible or 200 read). No policy had been run and no
row of any held-out page had been looked at when this was decided; the only
quantity seen was each page's count of Km rows, which the eligibility rule
itself computes.

## 2. An EC number BRENDA has no page for (2026-12-24)

EC 1.14.2.2 is in the ExPASy index but BRENDA answers HTTP 404 for it, every
time. The protocol did not name this case. It is recorded as a page read with
0 Km rows (ineligible), which is what an empty page would be, and the walk
continues. `fetch_errors.tsv` keeps the attempts that preceded this decision.
Decided before any policy was run.

---

# Entries written after the results were seen

The sentence at the top of this file ("before any policy was run") holds for
entries 1 and 2 above and for nothing below. Everything below was written
**after** the held-out results were seen, prompted by the audit of 2026-12-24
(`AUDIT.md`). The entries carry the date of the audit and of the scripts that
answer it, 2026-12-24; the text was added to this file on 2026-12-26 (UTC). The
run, labels and scores as first produced are in commit `3d131bd` and are not
changed. No query, enzyme or label is removed.

## 2, amendment. Four EC numbers without a page, not one (2026-12-24, after results)

Entry 2 names EC 1.14.2.2 only. `fetch_log.tsv` has four entries of zero bytes:
1.14.2.2, 3.1.23.21, 3.1.23.15 and 3.1.1.119. The sampler stores an empty body
when BRENDA answers HTTP 404. All four are logged with 0 Km rows and are
ineligible; each counts as one of the 200 pages read, so 196 of the 200 had
content.

The pages of ineligible EC numbers were not stored, only their byte count,
SHA-256 and Km row count (`fetch_log.tsv`). The row counts of the 157
ineligible pages that had content cannot be re-derived from this repository.

## 3. Candidate queries came from the parser's rows, not from the page (2026-12-24, after results)

PROTOCOL.md takes the candidate (organism, compound) pairs from the rows "on
the page". `run_heldout.py` took them from the rows Caterva's own parser
yields. A row the parser cannot read therefore could not become a query, which
favours policy C. This was not declared before the run.

The pages were re-read with `page_reader.py` (BeautifulSoup, no Caterva import)
and the protocol's rule applied to that reading by `enumerate_page_queries.py`.
Counts are in `paper/results/heldout_page_enumeration.json`; the audit's come
from its own reader, which is not in the repository.

| count | recomputed | AUDIT.md |
|---|---|---|
| page rows, Km + kcat + Ki, 39 pages | 3556 | 3556 |
| rows the parser yielded | 3191 | 3191 |
| page rows not yielded | 365 | 345 |
| of them with a value (numbers + ranges) | 172 (155 + 17) | 166 (151 + 15) |
| of them "additional information", no value | 193 | 179 |
| distinct candidate pairs on the pages (valued rows) | 1609 | 1609 |
| candidate pairs in the harness | 1505 | 1505 |
| page pairs not in the harness / harness pairs not on a page | 109 / 5 | 109 / 5 |
| page-rule answerable queries | 386 | 386 |
| answerable queries asked | 382 | 382 |
| in both | 363 | 363 |
| page-rule answerable queries never asked | 23 | 23 |
| asked answerable queries that are not page-rule queries | 19 | 19 |
| tables (of 117) with a different answerable query set | 20 | 20 |

**The difference.** Only the count of rows not yielded differs. Here all 3191
parser rows are paired one to one with a page row, so 3556 - 3191 = 365 rows
are left over, and 172 + 193 = 365. The audit's 166 + 179 = 345 is 20 short of
the difference between its own two totals. Why is not known: its script was not
kept, and counting by distinct row content instead of by row did not reproduce
its figures. The recomputed 172 is used: 172/3556 = 4.8% of page rows,
172/3363 = 5.1% of page rows with a value.

**Reading of the rule.** A row whose value cell says "additional information"
has no value to return and is not counted as a row of that quantity. Counting
such rows would give 1707 candidate pairs instead of 1609, and 392 answerable
queries, 31 of them not among the 386. Those 31 were not run.

**Unanswerable queries.** The page rule gives 94; 91 were asked; 88 are the
same. Six page-rule ones were never asked: in three tables (1.1.3.17 kcat,
1.21.99.4 Km, 2.7.1.82 Km) the organism is the same but the first-ranked
compound differs, and in three (1.21.99.4 kcat, 2.7.1.82 Ki, 3.1.26.3 Ki) the
parser yielded no named row, so nothing at all was asked. The audit reports
the first three and not the other three.

**Cells misread.** 25 rows were yielded with a wrong organism or compound cell:

* "Ovis aries aries" is stored as "Ovis ariesaries": 7 Km rows of 1.1.1.122.
* "Betaine aldehyde" (a compound) is taken for an organism: 16 rows of
  1.1.3.17 (7 Km, 8 kcat, 1 Ki). In 13 of them the commentary, and in 2 "unknown
  compound", stands in the compound cell. In the other one organism and compound
  are swapped. The audit names the Km rows only.
* The same happens to "Carbamoyl phosphate" (1 Km row, 6.3.1.21) and "Ethidium
  bromide" (1 Ki row, 3.1.26.3). The audit does not name these.

Every valued row not yielded and every misread cell is listed in
`paper/results/heldout_parser_misreads.csv` and `.md`. Under the protocol they
count against policy C's parser. `parse_failures: []` in
`heldout_run_meta.json` counts exceptions only.

**Flagged query.** `1.1.1.122:km:a5` asks for the organism "Ovis ariesaries",
a string that is on no page (the page says "Ovis aries aries"). It is one of
the 19. It is not removed: it stays in every denominator, and B1, B2 and C all
answered it.

**Supplementary set.** The 29 page-rule queries never asked (23 answerable, 6
unanswerable) were run afterwards by `run_supplement.py` and are reported beside
the main results, never merged with them. The parser does not yield, or
misreads, many of the rows these queries are about, so B1 and B2 work there on
the page rows of `page_reader.py`, in page order, by the protocol's definitions,
over rows that carry a value. C is the same call as in the main run. No request
was sent to PubChem: the refusal recorded in the main run was handed back
(entry 5). Results: `paper/results/heldout_supplement_queries.csv`,
`_rows.csv`, `_meta.json`; blind label tasks: `labels/supplement_tasks/`.
The audit had already run C on the 23 and read the answers unblinded before this
set was built, so its outcome was not unknown when it was specified.

## 4. "Tagged" and "isozyme-specific" split from "protein variant" (2026-12-24, after results)

PROTOCOL.md defines protein variant as "mutant, tagged, truncated, chimeric".
The labelling guide and `score_heldout.py`, both written after the protocol was
registered, gave "tagged" and "isozyme-specific" rows classes of their own and
left both out of the line printed as "PRIMARY ERROR". That was not declared, and
it lowers the headline error rate of every policy.

The headline is the protocol's class set: wrong organism, wrong compound,
protein variant **including tagged**, altered preparation or assay. The narrower
line without tagged rows is secondary. Isozyme-specific rows are not named by
the protocol and stay in a separate sensitivity line. With annotator A's labels
(B gives the same counts), rows in error of rows returned:

| line | B1 | B2 | C |
|---|---|---|---|
| **protocol's classes (headline)** | 265/473 = 56.0% | 43/382 = 11.3% | 17/368 = 4.6% |
| narrower, without tagged (secondary) | 259/473 = 54.8% | 36/382 = 9.4% | 7/368 = 1.9% |
| protocol's classes + isozyme-specific | 273/473 = 57.7% | 54/382 = 14.1% | 20/368 = 5.4% |

## 5. PubChem refused every request (2026-12-24, after results)

During the run `pubchem.ncbi.nlm.nih.gov` answered the first request with HTTP
503, "On the blacklist". The harness then sent it no other: 292 requests were
made by the resolver, 1 was sent, 291 were handed the same refusal unsent, 0
were answered (`paper/results/heldout_run_meta.json`). 45 of the 473 policy C
queries had a PubChem lookup fail; 44 of them were answered and 1 was refused
(`3.1.26.3:kcat:a3`, source `implausible_withheld`).

PubChem is used to identify buffer compounds. The 45 queries could not be re-run
from this network, which PubChem refuses, so whether any answer would change
with PubChem working is not known. The results are for the resolver with PubChem
unavailable.

## 6. The two annotators are not independent (2026-12-24, after results)

Annotators A and B are two runs of the same kind of AI annotator given the same
written guide. Their labels agree in all three fields on 1041 of 1044 tasks.
That measures the **repeatability** of one kind of reader. It is not agreement
between independent readers, it is not evidence that the labels are right, and
the "consensus" of A and B adds almost nothing to A alone. Any kappa between
them is to be described as repeatability. The labels remain provisional until a
human biochemist adjudicates them.

## 7. The supplement was labelled with a different wording of the guide (2026-12-26, after results)

The labelling guide was not in the repository until 2026-12-26. When both were
added (`labels/GUIDE.md`, word for word), they turned out to differ: the
supplement's guide was rewritten, not copied. It files a fusion protein or an
isolated domain under "tagged" where the main guide says "variant", and lists
"apparent value in whole cells" under "altered", which the main guide does not
mention.

The first two do not change a protocol-error count, which includes both classes.
Two of annotator A's supplement labels may depend on the wording: the isolated
reductase component of a multicomponent dioxygenase ("tagged") and the row in
"hypothyroid medium" ("altered"). Annotator B, given the same guide, marked both
"unsure". They are the two labels on which A's and B's supplement error counts
differ. The supplement was not relabelled, because its answers had been seen.
