# Held-out benchmark: adversarial audit

Audit of `PROTOCOL.md`, `DEVIATIONS.md`, `sample_enzymes.py`, `run_heldout.py`,
`score_heldout.py`, `paper/benchmark/run_devset.py` and `paper/results/heldout_*`,
made on 2026-12-24 (UTC) against the working tree at HEAD `d324f2e` (the run,
label and score files are untracked; nothing was committed or edited by this audit
except this file).

Every number below comes from a command run during the audit. Where possible the
check used code written for the audit (an HTML reader built on BeautifulSoup that
calls no Caterva function, a separate scorer, a separate Wilson solver) instead of
the harness's own functions. Audit scripts are not in the repository.

## Verdicts

| # | check | verdict |
|---|---|---|
| 1 | sample equals what the hash rule yields | PASS (two documentation gaps) |
| 2 | query enumeration equals the protocol's rule | FAIL (undeclared deviation; measured effect small) |
| 3 | B1 and B2 as the protocol states, not weakened | PASS |
| 4 | policy C is the released resolver, nothing stubbed, failures counted | CONCERN |
| 5 | no query, enzyme or label removed after results | PASS |
| 6 | scoring arithmetic | PASS |
| 7 | Wilson intervals | PASS |
| 8 | annotation blind, and judgement rather than a keyword script | PASS for blindness and judgement; CONCERN for independence of A and B |
| 9 | overstatement in the summary | CONCERN |

## 1. Sample: PASS

Evidence (recomputed without `sample_enzymes.py`):

- Population 8472 EC numbers; `git grep` exclusion finds 1040 contacted EC numbers at
  each of `9123eea` (protocol commit), `d324f2e` and HEAD; 7453 ranked. The ranking
  recomputed from `sha256("caterva-heldout-2026-12-24:" + ec)` is identical, line for
  line, to `ranking.tsv`, which was committed in the protocol commit (19:26:44 UTC),
  13 s before the first logged fetch (19:26:57).
- `fetch_log.tsv` has 200 lines, 200 distinct EC numbers, and their set equals the
  first 200 of the ranking. 39 have `eligible = yes`; all 39 and only those have
  `km_rows >= 10`. Walking the ranking, 40 eligible is not reached within 200 pages,
  so the stop is the 200-page rule and the sample is 39.
- `pages/` holds 39 files, exactly the eligible set; every file's SHA-256 and byte
  count equal the log. The harness re-parses the same Km row counts (its meta lists
  no difference).
- The log is not in rank order; that is the re-walk described in DEVIATIONS 1
  (82 first-pass failures, file `fetch_errors_first_pass.tsv` has 82 lines).

Gaps (not failures of the rule):

- DEVIATIONS 2 names one EC number without a BRENDA page (1.14.2.2). The log has
  four zero-byte pages: 1.14.2.2, 3.1.23.21, 3.1.23.15, 3.1.1.119. The audit asked
  BRENDA for two of them (3.1.23.21, 3.1.1.119): HTTP 404 both. All four are
  ineligible either way.
- Ineligible pages are not stored, only their SHA-256 and row count, so the 157
  non-empty ineligible row counts cannot be re-derived offline. 18 pages are logged
  with 5 to 9 Km rows. Eligibility is counted with Caterva's parser (as the protocol
  says), and section 2 shows that parser does not read every row, so the sample leans
  toward pages the parser reads well.

Fixes: name all four 404 EC numbers in DEVIATIONS 2; keep ineligible pages (or state
that they were not kept).

## 2. Query enumeration: FAIL (undeclared deviation; measured effect small)

What holds: recomputing the hash rule
`sha256(ec + "|" + quantity + "|" + organism + "|" + compound)`, first five, plus the
unanswerable rule, from `heldout_rows.csv` reproduces all 473 queries (382 answerable,
91 unanswerable) with no table differing. For every unanswerable query the audit's own
page reader confirms the organism has no valued row in that table (one has only an
"additional information" row), and the page rule picks the same organism in all 91.

What does not hold: the protocol takes candidates from the pairs "on the page". The
harness takes them from the rows Caterva's parser yields. The audit read the 39 pages
with its own reader (page order, organism = third cell, summary rows skipped):

- 3556 page rows against 3191 parsed rows. Of the 345 the parser does not yield, 179
  are "additional information" rows (no value) and 166 carry a value (151 numbers,
  15 ranges): 166/3556 = 4.7% of page rows. Almost all have an organism cell the
  parser's organism pattern rejects ("Bacillus sp.", "Rattus sp.",
  "Escherichia coli K-12", "Anoxybacillus flavithermus subsp. flavithermus", ...).
- Parser misreads that are not drops: "Ovis aries aries" is stored as
  "Ovis ariesaries" (EC 1.1.1.122); on EC 1.1.3.17 the compound "Betaine aldehyde"
  is taken for an organism, so seven Km rows lose their compound and one row has
  organism "Betaine aldehyde", compound "Alcaligenes sp.".
- Candidate pairs: 1609 on the pages, 1505 in the harness; 109 page pairs are not in
  the harness and 5 harness pairs are not on any page.
- Queries: the page rule gives 386 answerable queries; 382 were asked; 363 are the
  same. 23 page-rule queries were never asked, 19 asked queries are not page-rule
  queries, and one asked query (1.1.1.122:km:a5, organism "Ovis ariesaries") names an
  organism that is not on the page. 20 of 117 tables have a different query set.
  For the five EC numbers drawn with `random.seed(20261224)` (1.14.12.18, 3.2.1.131,
  3.6.1.12, 6.1.1.16, 7.2.2.13): 10 of 15 tables equal, 5 differ.
- Three unanswerable queries carry a different compound from the page rule's
  first-ranked compound, for the same reason.

The queries that were dropped are exactly the ones whose rows the tool's parser cannot
read, which is the direction that flatters the tool, and PROTOCOL.md says a parser
failure counts against C and is reported. Neither DEVIATIONS.md nor the summary
mentions it; `heldout_run_meta.json` reports `parse_failures: []` because only
exceptions are counted.

Measured effect: the audit ran the same resolver call the harness makes on the 23
unasked page-rule queries (stored pages, a private copy of the HTTP cache). C answered
22 and refused 1 (the only row is "recombinant isozyme b"). Read unblinded by the
auditor, 19 of the 22 answers are plain rows; 3 are arguable (a "glycosylated" enzyme
row that C itself flags; a row "in hypothyroid medium" chosen after the other was set
aside as implausible; for "thyroxine" a row named "L-thyroxine", 0.009 mM, chosen over
the one row named "thyroxine", 0.003 mM). These 23 are not blind-labelled and are in
no reported rate.

Fixes:

1. Record the deviation in DEVIATIONS.md: candidates are the parser's rows, with the
   counts above.
2. Add the 23 page-rule queries as a supplementary set, run all three policies, give
   them blind label tasks, and report them beside the main table (not merged).
3. Report silent parser misreads per page (rows on the page not yielded; cells
   misread), not only exceptions, and state the "Ovis ariesaries" query.

## 3. B1 and B2: PASS

- Order: within every table the harness rows are in page (document) order. The two
  tables where an automatic alignment failed (1.1.1.122 Km, 1.1.3.17 Km) fail because
  of the misreads in section 2, not because of order.
- B1 (first row in page order whose compound contains the query compound, any
  organism) and B2 (first row with equal organism and compound), re-implemented on the
  audit's page reader for all 473 queries: B1 returns the same row in 464, a different
  row in 9; B2 the same row in 380, both refuse in 91, a different row in 1, and in 1
  (the "Ovis ariesaries" query) the audit's B2 refuses where the harness answers.
- Every difference traces to a row the parser does not yield. In two of the nine B1
  differences the true first hit is a wrong compound ("myo-inositol hexakisphosphate"
  for "phosphate"), so the harness's B1 is, if anything, slightly better than the
  page's. The baselines are not weakened. Matching is case-insensitive and
  whitespace-normalised, which can only help B2.

Note for readers, not a defect: B1 ignores the organism by definition, so its 100%
"answered" on unanswerable queries and most of its wrong-organism rate follow from
the protocol's definition. B2 is the informative baseline.

## 4. Policy C: CONCERN

Holds:

- `Tests/fallback_logic.py`, `Tests/brenda_client.py`, `Tests/http_retry.py` are
  unmodified against HEAD (last commit touching the first two: `51a5c5d`). The call is
  `resolve_kinetic_value(..., search_literature=False, allow_cross_species=False)`;
  `allow_cross_species=False` is the function's default, and `search_literature` is
  read once, after the BRENDA tiers return. UniProt and NCBI were asked for real.
- The only patches are a capture wrapper on `citation_from_brenda_entry`, the stored
  page as `html_provider`, a disk cache around `_live_get`, and a sleep shim.
- Status counts: C answered 368, refused 105, exception 0, answered-unidentified 0.
  The scorer counts any status other than "answered" as a refusal, so nothing is
  dropped. Refusal sources: cross_species_withheld 91 (all unanswerable),
  variant_withheld 11, implausible_withheld 2, not_found 1.
- An earlier complete run exists (copy in the session scratch area). Its
  `heldout_queries.csv` differs from the reported one in one line, and only in the
  row id given to the extra row (3.2.1.54:kcat:a4); no status, row or value changed
  between runs. The offline re-run differs in zero lines.

Concerns:

- PubChem refused every request ("On the blacklist", HTTP 503): 1 sent, 291 not sent,
  0 answered. 45 C queries had a PubChem lookup fail (44 answered, 1 refused). In
  `buffer_identity.py` a failed lookup yields status "unresolvable", so the effect is
  probably confined to buffer metadata, but the audit did not test that, and the
  product was not exercised with PubChem working. This is in `heldout_run_meta.json`
  and absent from `heldout_summary.md`.
- No commit hash or file hash of the resolver is recorded in the run metadata, and
  the result files are untracked, so "the benchmark commit" of PROTOCOL.md does not
  exist yet.
- The cache wrapper adds up to two retries on a transport error that the product does
  not make. The reported run used none (transport_retries 0), so no effect here.
- Silent parser misreads are not counted against C (section 2).

Fixes: state the PubChem outage in the summary and re-run the 45 queries from a
network PubChem serves (report both); write `git rev-parse HEAD` and the SHA-256 of
the three resolver files into the run metadata; commit the run before scoring.

## 5. Nothing removed: PASS

- The 39 eligible EC numbers equal the EC numbers in `heldout_queries.csv` and in
  `heldout_rows.csv`. 473 queries x 3 policies = 1419 lines, every query has all
  three policies.
- The label-task set recomputed from the CSVs (every returned row plus every
  exactly-matching row) has 1044 pairs and equals `task_index.tsv`. Both annotators
  have 1044 valid labels, no missing, duplicated or unknown id.
- Denominators in the scorer are the full sets (473 queries; 473 / 382 / 368
  answered).
- Run 1 against the reported run: no decision differs (section 4).

## 6. Scoring arithmetic: PASS

A separate scorer (own label loader, own class logic, own "usable row exists" rule)
recomputed, for tool, A, B and consensus and for B1, B2, C: answered, primary error,
primary + tagged, primary + tagged + isozyme, usable, unresolved, coverage, lost
coverage, no-usable-row-answered, justified refusals, and the unanswerable counts.
123 numerator/denominator pairs compared with `heldout_summary.json`: 0 mismatches.
Running a copy of `score_heldout.py` into a scratch directory reproduces
`heldout_summary.json`, `heldout_summary.md` and `heldout_for_adjudication.md`
byte for byte.

Recomputed headline counts (annotator A; B is the same except coverage denominators
of 353):

| measure | B2 | C |
|---|---|---|
| answered | 382/473 | 368/473 |
| primary error (wrong organism, wrong compound, variant, altered) | 36/382 = 9.4% (6.9-12.8) | 7/368 = 1.9% (0.9-3.9) |
| protocol's classes (primary + tagged) | 43/382 = 11.3% (8.5-14.8) | 17/368 = 4.6% (2.9-7.3) |
| primary + tagged + isozyme | 54/382 = 14.1% (11.0-18.0) | 20/368 = 5.4% (3.5-8.2) |
| coverage (strict) | 325/354 = 91.8% (88.5-94.2) | 344/354 = 97.2% (94.9-98.5) |
| lost coverage | 0/354 | 2/354 |
| unanswerable, value returned | 0/91 | 0/91 |

Tool labels (circular for C): B2 38/382, C 6/368 primary; coverage 335/362 and
359/362.

## 7. Wilson intervals: PASS

All 19074 intervals in `heldout_summary.json` with a non-zero denominator were
re-derived by bisection of the score equation (no closed form shared with the
scorer): 0 differ by more than 2e-6. The intervals treat queries as independent;
the summary also gives an enzyme-level bootstrap, which is the appropriate one for
39 clusters.

## 8. Annotation: PASS (blind, judgement); CONCERN (independence)

- Task files have the columns id, ec, enzyme_name, quantity, query_organism,
  query_compound, row_organism, row_compound, row_value, row_commentary. No policy,
  status or tool column; order is by hash of the task id.
- The annotators' session records show each batch was read and labelled line by line
  and written as literal lines; the only scripting was assembling the TSV and
  checking ids. The instruction forbade keyword scripts, Caterva code and
  `paper/results/`. Notes show judgement a keyword rule would miss ("A33U mutation is
  in the tRNA substrate, not the enzyme").
- Auditor's own labels on 30 tasks drawn with `random.seed(20261224)` from the 1044,
  assigned before looking at A or B: 30/30 identical to A on all three fields, 30/30
  to B.
- A targeted look at the 344 C answers A labels plainly usable: 40 have a commentary
  containing a risk word; 29 of those contain "recombinant", and most of the others
  are ordinary assay components or carry a reasoned note. Three are arguable and the vocabulary has no class for them: an
  "apparent Km" in a cell line (1.21.99.4:km:a2), an "apparent dissociation constant"
  (7.2.2.13:km:a1), and a "half maximum inhibition of pump current" filed as a Ki
  (7.2.2.13:ki:a2).

Concern: A and B are two runs of the same kind of AI annotator given the same written
guide. They agree on 1041/1044 tasks and on 673/673 returned rows. That measures the
repeatability of one reader, not agreement between independent readers, and the
"consensus" source adds almost nothing to A.

Fixes: describe the A/B kappa as repeatability; add a class (or note) for "not the
quantity asked" rows; have the human adjudicator label a random subset blind as well
as the listed disputed items.

## 9. Overstatement in the summary: CONCERN

1. The line printed in capitals, "PRIMARY ERROR", leaves out tagged rows. PROTOCOL.md
   lists tagged under protein variant, so the protocol's rate for C under the
   annotators is 17/368 = 4.6% (2.9-7.3), not 7/368 = 1.9%. The summary does print the
   protocol line, as a "sensitivity" line. The tagged / isozyme split was introduced
   in the labelling guide and scorer, after the protocol, and is not in DEVIATIONS.md.
2. The tool-label section comes first. Its C figures (6/368, coverage 359/362) are
   circular, as the file says; the first table a reader meets is the most favourable.
3. Kappa of 0.994 to 1.000 between A and B reads as validation and is repeatability
   (section 8).
4. Absent from the summary: the PubChem outage (45 queries); that queries come from
   the parser's rows (23 page-rule queries not asked, 166 valued page rows unread,
   one query with a mangled organism name); that no code commit is recorded.
5. Queries use the page's own organism and compound spelling, so B2 and C cannot
   return a wrong organism or compound on an answerable query by construction (both
   are 0). The benchmark does not test name resolution, and the comparison with B2
   is about variant, tagged, isozyme and altered rows only. The summary should say so.
6. "All queries" pools 91 unanswerable queries on which B2 and C behave identically
   (0/91 and 0/91). The answerable-only tables are the ones that separate B2 from C.
7. The C against B2 difference rests on few enzymes (under A, C's primary errors come
   from 5 of 39 enzymes and B2's from 17); the bootstrap table shows this and should
   be the interval quoted.

Fixes: make the protocol's class set the headline line and move the tagged-excluded
rate to a secondary line (or record the change in DEVIATIONS.md with its date relative
to the results); put the annotator sections before the tool section; add a
"limitations of this run" block with items 4 to 6.

## Concrete fixes for the FAIL (check 2)

1. DEVIATIONS.md: add an entry stating that candidate pairs were taken from Caterva's
   parser output, not from the page, with the counts in section 2.
2. Run and label the 23 page-rule queries that were not asked, as a supplementary
   set reported beside the main results.
3. Report silent parser misreads as failures of C's parser: 166 valued page rows not
   yielded; "Ovis aries aries" mangled; "Betaine aldehyde" read as an organism.
4. Flag query 1.1.1.122:km:a5 as a query for an organism name that is not on the
   page; do not remove it.
