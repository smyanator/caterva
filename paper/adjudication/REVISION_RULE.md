# What the adjudication is allowed to do to this paper

**Written 2026-12-29, before any human has read a single row.** That timing is
the whole point. Every rate in the manuscript is a rate of *commentary-labelled*
attribution error: an AI annotator read each BRENDA row's commentary and judged
whether it describes the natural, untagged enzyme in an ordinary assay. The
adjudication in this directory replaces those labels with a biochemist's on a
sample of rows. A rule written after the disagreement rate is known is not a
rule; it is a negotiation. So the rule is written now, committed now, and the
commit that contains it is older than the first filled worksheet.

This file binds the author. It does not bind the adjudicator, who should label
the rows as they see them and never read this file's thresholds before
finishing a worksheet.

---

## 1. What gets measured

`score_adjudicated.py` reports, for each annotator run:

- **d** — the fraction of adjudicated rows whose **error verdict** differs from
  the AI annotator's (`is_error` true against false, in either direction). Not
  the fraction with any label difference: a row moving between `usable` and
  `unsure`, or between `usable` and `isozyme`, changes no published number.
- **κ** — Cohen's kappa on that same binary verdict, because the class is
  lopsided and raw agreement flatters it.
- **d⁺** — of the disagreements, the fraction where the human calls an error
  that the AI called clean (**undeclared error**, the kind that harms a user).
- **d⁻** — the reverse (the AI was over-strict).

All four are computed per tier, because the tiers are not exchangeable: tier 1
is enriched for score-deciding rows and tier 2 is the control sample of rows
everyone called usable.

## 2. The thresholds, and what each forces

The bands are on **d**, measured on tier 1 and tier 2 separately. Where the two
tiers fall in different bands, **the worse band governs**.

| Band | d | What it forces |
|---|---|---|
| **A** | < 5% | The published rates stand. Report d, κ and the tier-2 bound in Methods and in the abstract's estimand sentence. Keep "commentary-labelled" in the title. |
| **B** | 5–15% | Every rate is **recomputed on the adjudicated rows** and reported beside the AI-labelled rate, with the AI rate retained as the registered one. The abstract leads with the adjudicated rate. Any comparison whose sign changes is reported as sign-unstable in the abstract, not in the discussion. |
| **C** | 15–30% | The AI-labelled rates are **demoted to a sensitivity analysis**. The primary rates are the adjudicated ones, on the adjudicated rows only, with their smaller denominators and wider intervals shown. The title drops the claim to the adjudicated subsample. Section 2's novelty claim is withdrawn unless the full-text reading (guide item 1.4) independently supports it. |
| **D** | > 30% | The labelling is **not fit for the purpose** and the manuscript cannot report attribution rates at all. What remains is published as a dataset-and-method paper: the benchmark, the protocols, the packet and the disagreement itself, with the rates withdrawn. This is a withdrawal of the result, not a reframing of it, and the abstract says so in its first sentence. |

**Band D is a real possibility and is not a failure of the project.** A 1,077-row
blinded packet that shows a machine annotator cannot do this job is a more
useful publication than a rate nobody checked.

## 3. Rules that bind regardless of band

1. **No threshold moves after the fact.** If d lands at 15.4%, the band is C.
   There is no rounding toward the band the author prefers, and no "effectively
   band B". The script prints the band; the author does not choose it.
2. **No re-adjudication of a row because its verdict was inconvenient.** A row
   may be sent back to the adjudicator only for a stated procedural defect —
   a corrupted worksheet, a row shown with the wrong commentary, a missing
   citation the adjudicator needed — and the reason is recorded in
   `DEVIATIONS.md` with the date, before the row is re-read.
3. **No dropping the control tier.** If tier 2 lands in a worse band than tier 1,
   that is the finding: the annotator's false negatives are worse than its false
   positives, and the undeclared-error rate the paper calls unmeasured becomes a
   measured and bad one. The temptation to report tier 1 alone is the single
   most likely way this adjudication goes wrong.
4. **The third sample's primary outcome is re-read under the adjudicated labels
   if any of its 4 withheld queries is adjudicated**, and the result is reported
   whichever way it falls, under both the strict and the tag-as-usable
   conventions, as the protocol already requires.
5. **Annotator A's audit (tier 3) is reported even if it is clean.** Especially
   if it is clean: that is the only evidence the primary results rest on
   anything, and it was drawn by the seed alone for exactly that reason.
6. **If the adjudication stops part way,** whatever was read is reported, with
   the stopping point and the reason. The worksheet order is seeded, so a
   prefix is an unbiased subsample of its tier — except at the front, where the
   registered-outcome rows sit on purpose. The analysis says which rows those
   are and reports the rest separately.
7. **Nothing in this file licenses a second adjudication to overturn the first.**
   A second reader is a third-rater arbitration of specific disagreements, as
   the submission guide's "minimum defensible version" describes, decided before
   the first reader's verdicts are known.

## 4. What the author has already written down, so it cannot be claimed later

- The expected direction. The author expects **d < 10%**, mostly in direction
  d⁻ (the AI over-strict on ambiguous commentary), and expects tier 2 to be
  cleaner than tier 1. Writing this down means a result in the other direction
  cannot be narrated as "what we expected all along".
- The number that would most embarrass the paper: a tier-2 **d⁺ above 3%**,
  because the manuscript currently treats rows labelled usable as correct
  answers and 3% of 300 is enough to move every arm's rate at once.
- That the author is not a biochemist, has not read the source papers, and
  cannot adjudicate a disagreement between two trained readers. Where that
  arbitration is needed and unavailable, the disagreement is reported unresolved
  rather than settled by the author.

## 5. How this is enforced

`Tests/test_adjudication_packet.py` holds the file's thresholds against
`score_adjudicated.py`, so the bands in the table and the bands the script
prints cannot drift apart. The test fails if a band's boundary is edited in one
place and not the other — which is the mechanical half of rule 3.1.
