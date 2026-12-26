# Held-out benchmark: protocol fixed before any held-out page was read

Committed on 2026-12-24 (UTC), before `sample_enzymes.py --fetch` was run for
the first time. The commit that adds this file is the timestamp; the fetched
pages are added in a later commit, each with its SHA-256.

## Why a held-out set

Every guard in Caterva's literature resolver was written, and debugged,
against a handful of BRENDA pages (hexokinase, lactate dehydrogenase,
acetylcholinesterase, chymotrypsin, trypsin and the others in
`Tests/fixtures/`). A result on those pages is a development-set result. This
protocol fixes, in advance, a sample of enzymes the code has had no contact
with, the queries asked of them, the policies compared and the scores
reported, so that none of those choices can be made after seeing an outcome.

## Population and exclusion

* Population: every EC number in `caterva/enzymes/data/enzyme_index.json.gz`
  (ExPASy ENZYME release recorded in that file).
* Excluded for development contact: any EC number whose text occurs in any
  file tracked by git at the commit that adds this protocol, other than the
  enzyme index data files under `caterva/enzymes/data/` and this `paper/`
  directory. (`sample_enzymes.py` computes this with `git grep`.)

## Sampling rule

1. Rank the remaining EC numbers by
   `sha256("caterva-heldout-2026-12-24:" + ec)` in ascending hex order.
2. Walk the ranking. For each EC number fetch its BRENDA page once
   (`https://www.brenda-enzymes.org/enzyme.php?ecno=<ec>`), waiting at least
   10 s between requests.
3. An EC number is **eligible** if Caterva's own table parser (`parse_brenda_km_html`, every organism, every compound) reads at least
   10 Km rows from the page. Ineligible pages are recorded with their row
   count and skipped.
4. Stop at 40 eligible EC numbers or 200 fetched pages, whichever comes first.
   Whatever number is reached is the sample; it is not topped up by any other
   rule.

## Queries

For each sampled EC number and each quantity (Km, kcat, Ki):

* candidate queries are the distinct (organism, compound) pairs that have at
  least one row of that quantity on the page;
* they are ranked by `sha256(ec + "|" + quantity + "|" + organism + "|" + compound)`
  and the first 5 are taken (all of them if there are fewer).

Each query is asked as written on the page (BRENDA's organism name and
compound name). In addition, for every sampled EC number, one **unanswerable**
query per quantity is asked: the organism *Homo sapiens* (or, if *Homo
sapiens* has rows for that quantity, the first of *Mus musculus*, *Rattus
norvegicus*, *Escherichia coli*, *Saccharomyces cerevisiae* that has none)
with the first-ranked compound. The correct behaviour on an unanswerable query
is to return no value for that organism.

## Policies compared

* **B1, naive first hit**: the first row of the quantity's table whose
  compound name contains the query compound as a substring, any organism.
* **B2, filtered first hit**: the first row whose organism equals the query
  organism and whose compound name equals the query compound exactly; no
  screening of the row's commentary.
* **C, Caterva**: the resolver as released (v0.7.1 code path plus whatever is
  on this branch at the benchmark commit), answering or refusing.

## Labels and scores

Each row a policy returns is labelled, from the row's own BRENDA text
(organism column, compound column, commentary), as one of: usable;
wrong organism; wrong compound; protein variant (mutant, tagged, truncated,
chimeric); altered preparation or assay (immobilised, detergent, D2O,
inhibitor present, and similar). Two label sources are reported side by side
and never merged:

1. **Tool labels**: Caterva's own row classifiers. Circular for policy C by
   construction; reported for completeness.
2. **Independent provisional labels**: assigned from the raw row text by an
   annotator that is shown the row but not any policy's output and does not
   call Caterva's classifiers. In this session that annotator is an AI
   assistant, so these labels are **provisional and unadjudicated**. A human
   biochemist's adjudication against the primary papers is required before any
   of these numbers is submitted to a journal.

Reported, each with numerator, denominator and a Wilson 95% interval:

* mis-attribution rate per policy and per error class
  (returned rows with a non-usable label / queries answered);
* coverage: queries answered with a usable row / queries for which the page
  holds at least one usable row;
* abstention rate of policy C, split into justified (no usable row exists)
  and lost coverage (a usable row exists);
* on unanswerable queries: how often each policy returns a value anyway.

## What will not be done

No query, enzyme or label is removed after results are seen. A parser failure
on a held-out page counts against policy C and is reported as such. If the
resolver is changed because of something this benchmark reveals, the numbers
reported are those from before the change, and the change is described.
