# ADR 0184: A value BRENDA has only for an altered enzyme is refused

**Status:** Accepted, implemented (the owner's decision, 2026-12-26)

**Date:** 2026-12-26

**Relates to:** ADR 0092 (preparations are reported; its decision not to refuse
them is superseded here, the rest stands), ADR 0029 (a mutant's constant is not
the enzyme's), ADR 0024 (another species' value is an opt-in), ADR 0182 (rows
are ranked before one is chosen)

## Context

Many BRENDA rows say they measured something other than the enzyme as found:
"His-tagged enzyme", "GST fusion protein", "truncated enzyme", "variant
I22/S175". Caterva already preferred a plain row to such a row. When no plain
row was left it returned the altered one, with a note.

In the second held-out benchmark (`paper/heldout2/`, scored at commit
`70b0011`) 40 of Caterva's answers were wrong. On 19 of those 40 the baseline
that refuses altered rows had refused. By enzyme, not by answer: ten answers
about ONE natural variant of ONE enzyme ("variant I22/S175", EC 1.16.1.8), six
on fusion proteins of three enzymes, three on tagged proteins of two.

That is weaker evidence than it looks:

* The benchmark's protocol counts a value measured on an altered enzyme as
  wrong by rule. The 19 show that Caterva answered with such values, not that
  the numbers differ from the plain enzyme's.
* The ten variant answers are of one enzyme. The second annotator called five
  of them usable, noting that I22/S175 is the natural reference allele. If
  that is right, refusing them is a loss.
* Nine of the 19 carried a note saying what the row measured; the ten
  variant answers carried none, because the named-variant note was added
  afterwards (commit `d9f1501`). So the benchmark does not show that a note
  failed to stop these answers. It shows that most of them were silent.

ADR 0092 had considered this for tags and modifications and decided against it.
Its reasons still hold as facts: nobody adds a tag to change the kinetics; one
study of the same tag at both ends of one enzyme found lower activity but
unchanged substrate affinity for one end and little effect for the other
(Miskovic et al. 2024, doi:10.3390/ijms25147613); and BRENDA does not say where
a tag sits. What is new is the count above and the owner's choice that an
unknown effect should be asked about rather than carried. This is a choice of
default, not a finding that these values are wrong.

## Decision

When every row left after the other checks measured an altered enzyme, the
constant is refused. The source is `altered_withheld`, and
`altered_values_available` lists each row's value, what it measured and its
BRENDA reference.

`row_form.altered_enzyme` decides what is altered: tagged, fused, chimeric,
truncated, chemically modified, immobilised and otherwise engineered enzyme, a
drug-resistant variant and a named variant.

The value can still be asked for. It is then carried with the note it had
before.

| surface | how to ask |
|---|---|
| `caterva compose`, `scientific resolve`, `scientific simulate --resolve`, `scientific report` | `--allow-altered` |
| HTTP API (a query, and a `POST /api/simulate/model` body), runner payload, `report_lab.py` parameters | `allowAltered: true` |
| Studio, Compose screen | "Allow altered enzymes" |
| Python | `allow_altered=True` |

Seven limits:

* **A modification the row says did not matter is still carried**, for the
  quantity it names only ("does not alter the Km value"), as in ADR 0092, and
  only for the alteration the clause is about: a row that is also truncated
  is still refused.
* **Forms that may be the enzyme itself are still carried with their note**
  (`row_form.MAY_BE_THE_ENZYME`): sulfated, a named modification state,
  refolded, from a treated animal or plant, a named domain, a natural subtype
  such as HIV-1 protease "subtype B". They rank after a plain row and before
  an altered one.
* **What the row says is not the enzyme is not an alteration of it.** A tag
  or truncation of the SUBSTRATE or of a partner protein ("with GST-tagged
  c-Jun as substrate"), a tag the row says is absent or was cleaved off, a
  "non-immobilized" control, a native metal ("Cu-NIR"), a drug-resistant
  STRAIN and a complex with the enzyme's own subunit are all read as the
  plain enzyme (`row_form._first_construct`).
* **Assay conditions are not alterations.** A detergent or cosolvent is noted
  as before.
* **`--allow-altered` does not admit a mutant**, which needs `allow_variants`
  (ADR 0029). Allowing variants, or naming a mutant, admits a named variant
  but not a tag.
* **A row whose one value covers several forms is still refused**, named by
  the altered one. Human hexokinase I's Ki row (BRENDA ref 640262) reads
  "recombinant HK I, a truncate HK I form ..., and the 50 kDa C-terminal half
  of HK I": the plain enzyme is among them, and the refusal says "an isolated
  domain".
* **`cross_species_altered_only` is a hint, not a promise.** It names the
  organisms whose rows are ALL altered. An organism whose only plain row a
  later check rejects (an inhibitor in the assay) is not named, and opting
  into it alone still ends in a refusal.
* **Nothing takes the refused row's place.** Rows an earlier check rejected (an
  inhibitor in the assay, a mutant) stay rejected, and another species' value
  is not used for an organism that has altered rows of its own.

When only other organisms have rows, `cross_species_altered_only` names those
whose rows are all altered, so no front end offers `--allow-cross-species`
alone for a value that would then be refused.

## Why not the alternatives

* **Keep returning it with a note.** This answers more questions. The owner
  chose refusal, as closer to Caterva's rule of refusing rather than
  misleading.
* **Refuse mutants and variants only.** A tag often leaves Km unchanged, but
  the row usually does not say whether it did, so Caterva cannot tell which
  tagged rows are safe. This is the closest alternative, and a new sample
  could show that tags should go back to being carried.
* **Choose again from the rows without the altered ones.** That can bring back
  a row an earlier check had rejected for a better reason.

## Consequences

* Fewer constants are filled by default. Recombinant enzymes are often
  tagged, and where BRENDA's only rows say so the constant is now refused.
* Rows that measured a tagged enzyme and do not say so are still returned.
  Caterva reads what BRENDA recorded.
* Replayed on the pages of both held-out samples, the change turns 11 of 374
  answers into refusals in the first and 19 of 786 in the second. No refusal
  became an answer. These pages are now development data: the replay says how
  often the rule acts, not how good it is.
* **It has now been measured, on a third sample, and the answer is mixed.**
  `paper/heldout3/` is 80 enzymes none of the earlier samples read, with the
  arms, outcomes and label guide committed before the first page was fetched
  (`heldout3/PROTOCOL.md`, commit `e790edd`; the one later correction is in
  `heldout3/DEVIATIONS.md`). The pre-registered primary outcome is wrong
  answers per answerable query, this rule on minus off, annotator A:
  **-0.5 points (95% enzyme-cluster interval -1.2 to 0.0), with usable answers
  unchanged (0.0, 0.0 to 0.0)**. The rule withheld four of 791 answers; with
  `allow_altered` all four came back, and the annotator called all four
  tagged, so refusing withheld four wrong answers and cost no usable one.

  **By the protocol's own rule that is "no difference shown", not a
  reduction.** The protocol fixed the reading before any page was read:
  refusing is said to lower the error rate only if the interval excludes 0.
  This interval ends at exactly 0, and not by rounding -- the difference is a
  count of whole queries, and in 5.13% of the 10,000 resamples no enzyme
  carrying one of the four is drawn, so the difference is exactly 0.
  `benchmark.py score` now prints that verdict itself
  (`summary.json`, `primary_reading`). What the sample shows is that the rule
  costs nothing and that a benefit of this size is below what 80 enzymes can
  resolve.

  Two pre-registered secondaries temper that. Undisclosed errors are 15 either
  way (0.0 points, 0.0 to 0.0): every one of the four was disclosed before, so
  by that measure the rule turns a disclosed answer into a refusal and nothing
  more. And the registered sensitivity analysis that counts a tagged construct
  as usable leaves both at 15 errors and gives the opt-in 0.5 points more
  usable answers -- the sign of the effect turns on the very question ADR 0092
  could not settle, whether a tag alters the enzyme. So this remains a choice
  of default, now with a measured cost of nothing and a measured gain that is
  small and conditional.

  What is left after the rule is mostly outside it. Thirteen of Caterva's 15
  remaining errors are rows the annotator calls `altered`, which in the label
  guide means a non-standard assay or preparation (cyclodextrin, 35% DMSO, an
  inhibitor present, a missing cofactor, iron for zinc, a complex with a
  partner protein) rather than an altered enzyme. Passing all 15 commentaries
  through `row_form.altered_enzyme` returns no reason for any of them,
  including the one chimera, which BRENDA names only as "FXIa/PKA4". So the
  rule withheld every row it can read and missed none; the residue is a class
  this rule does not address and the benchmark counts as wrong anyway. The
  numbers in `paper/` belong to the versions they name and are unchanged.
* A paper whose rows are all of one tagged construct loses all of them at
  once. Human LDH's two Ki rows for a quinoline sulfonamide (BRENDA ref
  739793) are both His-tagged, so both are refused and both are listed.
