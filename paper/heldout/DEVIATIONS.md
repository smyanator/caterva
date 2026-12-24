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
