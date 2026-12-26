# ADR 0183: What the resolver reads in a row, and what it returns rather than withholds

**Status:** Accepted, implemented

**Date:** 2026-12-26

**Relates to:** ADR 0003 (the plausibility bounds are a cross-layer contract;
this changes which bound the SELECTION step uses, and leaves that contract's
constants alone), ADR 0029 (variants are withheld; this narrows what counts as
a variant to the enzyme's own sequence), ADR 0182 (the chosen row is the median
of what survived, said out loud; the notes added here ride on that sentence)

## Context

A held-out benchmark of BRENDA pages — 39 EC numbers never used while the
resolver was written — was run against version 0.7.1 (commit d324f2e) and
reported in `paper/manuscript/main.tex` §§5.3–5.5 and
`paper/results/heldout_followup.md`. Nothing in `paper/` is touched by this
record: a changed resolver needs a new held-out sample before any new accuracy
claim, and the numbers there describe the resolver as it was.

The benchmark found five faults. Each was reproduced row by row against the
cached pages before anything was changed; the row ids below are the
benchmark's own.

### 1. Three ways of saying "tagged" that the row reader did not read

`row_form.construct_of` and `enzyme_preparation.classify` knew `His-tagged`
and `GST-fusion`, and did not know:

| commentary | EC, ref | rows |
|---|---|---|
| `C-term tagged enzyme`, `N-term tagged enzyme` | 1.1.1.200, 696497 | 2, 202-fold apart |
| `N-terminal polyhistidine tag` | 1.13.12.22, 729205 | 2 |
| `GST fusion UMP-CMP kinase` | 2.7.4.14, 645162 | 12 |

Eight of the eleven answers carried from a tagged row said nothing about it.
The patterns were anchored on the tag's name coming *before* the word
(`GST-fusion`, `His-tag`); these three put the partner first (`GST fusion
X`) or name only the terminus (`C-term tagged`).

Worse than silence, the 1.13.12.22 answers carried a reason that was false:

> 1 row(s) measured with a His tag added passed over for the same paper's
> control without it

Both of that paper's rows are tagged. The effector reader had taken the words
"a His tag" for an added compound, and the other tagged row for the paper's
untagged control. The row kept was the tagged one, so the sentence described
the opposite of what happened.

### 2. A lower kcat bound that rejects real measurements

Selection used its own floor of 1e-3 1/s, and refused two answerable queries
outright as `implausible_withheld`:

| value | enzyme | EC, ref |
|---|---|---|
| 0.00016 1/s | ethanolamine kinase | 2.7.1.82, 642040 |
| 0.0005 1/s (3 rows) | *Drosophila* Dicer-2 | 3.1.26.3, 716223 |

Both are real. Ten further unflagged rows from four EC numbers sit below that
floor, down to 1.1e-5 1/s (RNase P, 3.1.26.5, ref 655044). A processive or
RNA-cleaving enzyme turning over once an hour is not a unit slip, and
`PLAUSIBLE_FOR_SELECTION` was deciding it was.

### 3. A mutation in the substrate read as a mutation in the enzyme

`6.1.1.16:kcat:a2` (cysteine—tRNA ligase, *Methanosarcina mazei*) was refused
`variant_withheld (G57A)`. The row's commentary is

> value above, substrate tRNA3Cys isoacceptor 3, containing a G57A mutation

G57 is a base of the tRNA. The enzyme is wild type, and the query asked for
the mutant tRNA. `protein_variant.classify` matched `G57A` anywhere in the
commentary, so a substrate's mutation withheld the enzyme's constant.

### 4. Every row a prediction, reported as nothing found

`7.2.2.13:kcat:a2` (Na+/K+-ATPase, rabbit, K+) returned `not_found` with no
explanation. BRENDA's only two kcat rows for that pair are

> predicted, in the presence of 5.6 mM external K+ — 2.0–8.0 1/s (ref 675720)
> predicted, in the presence of 15 mM external K+ — 3.0–6.0 1/s (ref 675720)

Dropping them is right: a prediction is not a measurement. But `not_found` is
what an enzyme nobody has measured looks like, and these had been measured by
nobody *and* computed by somebody — a different fact, and the one a reader
would act on.

### 5. `D-CMP` answered with a `dCMP` row

`2.7.4.14:km:a3` asked for D-CMP and was given 1.1 mM (ref 645162), a dCMP
row. `compound_names.identity_key` folds hyphens out of a name to make
`D-fructose-1,6-bisphosphate` and `D-fructose 1,6-bisphosphate` one compound;
that same fold turns `D-CMP` into `dcmp`. The stereo descriptor D- and the
deoxy prefix d- are different molecules — a cytidine monophosphate against a
2'-deoxycytidine monophosphate — and the page holds both (`D-CMP` 0.02 mM,
`dCMP` 0.9–1.1 mM, 50-fold apart).

## Decision

### Read the three tag phrasings, and stop reading a tag as an added compound

`row_form._CONSTRUCTS` and `enzyme_preparation._TAGGED_RE` now also match a
partner named before `fusion` (`GST fusion`, `MBP fusion`, …), a bare terminus
with a tag (`C-term tagged`, `N-terminal polyhistidine tag`, `tagged at the N
terminus`), and `polyhistidine`/`poly-His`. Every pattern carries a `(?<!un)`
lookbehind: `untagged` is an explicit statement that the row is native, and
reading it as tagged would be the same fault in the other direction.

`_added_compounds` no longer takes a compound whose text names a tag or a
fusion. A tag is a property of the construct, which the construct reader
already reports; it is not something added to one assay and withheld from its
control.

### One lower bound for kcat, and a warning instead of a refusal

`PLAUSIBLE_FOR_SELECTION["kcat"]` now imports `KCAT_PLAUSIBLE_MIN_PER_S`
(1e-6 1/s) from `Tests/brenda_client.py` rather than declaring 1e-3 of its
own. There is one lower bound for a turnover number in this codebase, it is
the one ADR 0003 made a cross-layer contract, and the mirrored constants in
`caterva/core/data_structures.py` are unchanged — `scripts/check_plausibility_constants.py`
still passes.

A kcat below `KCAT_SLOW_WARN_PER_S` (1e-3 1/s, the old floor) is no longer
outside the plausible range. What happens to it depends on its company:

- **When the pool holds faster rows, it is passed over for them**, as one
  more preference tier in `_best_evidenced`, and the answer says so. This is
  the case the old floor existed for: human carbonic anhydrase's CO2 rows
  hold 1e-06 1/s (ref 729224) beside 13000, 600000 and 1.4e6, and the
  answer is still 600000 1/s, now with "1 row(s) turning over below 0.001
  1/s (as often a unit slip as a slow enzyme) passed over (1e-06 1/s) for
  faster rows".
- **When every row is that slow, the value is returned**, with a note on the
  result and in `chosen_because`:

  > 0.00016 1/s is an unusually slow turnover (below 0.001 1/s is one
  > turnover every quarter of an hour or less): real for a processive or
  > RNA-cleaving enzyme, but also what a unit slip looks like (per minute
  > read as per second, or a specific activity entered as a turnover
  > number), so check the paper before relying on it

This is the "lower it, or return it with a warning" question answered as
both: the bound moves to where ADR 0003 already put it, and the band between
the old floor and the new one is where the resolver says it cannot tell a
slow enzyme from a slip. `implausible_withheld` is still what a pool gets
when every row is past the bounds; for a kcat that now means above 1e8 1/s,
since a row below 1e-6 never reaches selection (`brenda_client` flags it).

### A mutation in the substrate is not a variant of the enzyme

`protein_variant.classify` blanks substrate-mutation clauses (`substrate tRNA…
containing a G57A mutation`, `mutant tRNACys(G15-C48)`, `RNA mutants`) before
looking for the enzyme's form. What is left decides: `wild-type enzyme,
mutant tRNACys(…)` is `wild_type`; `mutant enzyme E354A, wild-type tRNACys(…)`
is still `variant`; a row that says nothing else about the protein is
`unstated`, with a reason naming the substrate clause, rather than withheld.

Many enzymes are named after what they act on, and their mutants are the
enzyme's. The first version of this reader took "recombinant enzyme mutant
RNase III[DELTAdsRBD]" — a real row of EC 3.1.26.3 — for a mutant RNA, and
let an enzyme mutant through as the enzyme as found. So `RNase` and `DNase`
are not read as RNA and DNA, a substrate word followed within three words by
a name ending in "-ase" ("mutant DNA polymerase", "mutant tRNA synthetase",
"mutant peptide deformylase") is the enzyme's name, and the gap between a
substrate and its mutation may not cross the words "enzyme" or "protein".

### Say when every matching row is a prediction

`_brenda_entries` names the rows it drops as computed to its caller, and a
`not_found` built after such a drop carries them in
`KineticResult.predicted_values`, with a log line and the wording in
`Tests/lab_report.py`, `caterva/agents/adapters.py` (compose) and
`caterva/rates/literature.py`. The field crosses the runner boundary as
`predictedValues`, received by `ScienceAgentResult`, and the API's note
(`queryResolver.ts`) and the `scientific` CLI's sentence
(`src/literature/literatureResolver.ts`) say the same:

> every row found states a predicted (computed) value rather than a
> measurement — 2 1/s (BRENDA ref 675720, "predicted") — so none was used;
> the gap is the literature's method, not the search

The source stays `not_found`. A prediction genuinely is no measurement, and a
new refusal source would be a sixth branch for every switch in the Python, the
TypeScript mirrors and the guards to learn, to say something a field on the
existing branch says exactly as well.

### A stereo letter is part of the name

`compound_names` keeps the boundary after a leading `D-`, `L-` or `DL-` when
it squashes hyphens (`d-cmp` → `d_cmp`, while `dCMP` → `dcmp`), so the two are
no longer one compound. Every other hyphen still folds:
`D-fructose-1,6-bisphosphate` and `D-fructose 1,6-bisphosphate` remain one
compound, as do `dUMP` and `2'-deoxyuridylate`, `L-lactate` and `(S)-lactate`.

## Consequences

Answers that were silently tagged now say so, two answerable kcat queries are
answered instead of refused, a tRNA mutant's query is answered, a prediction-only
pool explains itself, and `D-CMP` is no longer answered with `dCMP`. The cost
is three new ways for the resolver to be wrong: a note on a row that is
native (a phrasing the lookbehind does not cover), a slow value returned that
really was a unit slip, and a substrate clause blanked that was the enzyme's
mutation after all. The first two are visible in the output a reader checks.
The third was measured: across the 1,260 distinct commentary strings of the
held-out rows and this repository's recorded pages, the three readers
(`protein_variant.classify`, `row_form.construct_of`,
`enzyme_preparation.classify`) change their answer for exactly ten, all
intended — five newly read as tagged or fusion constructs, one tagged row
the preparation reader now agrees is tagged, three tRNA rows no longer
variants, and "wild-type enzyme, mutant tRNACys(G15-C48)" now wild type.

A slow kcat that used to be set aside as implausible, with its own entry in
`set_aside`, is now passed over as a preference and named in
`chosen_because` only. `set_aside` keeps its meaning: outside the physical
bounds.

What is NOT claimed: any new accuracy number. The held-out sample this record
answers has now been read, so it no longer measures anything.

## Verification

Each fault has tests in `Tests/test_heldout_followup.py`, built on the real
rows' values, references and commentary. On the tree as it was (bb8893d), 20
of its 31 tests fail, at least one for every fault; the other 11 are the
guards against over-correcting (`untagged` stays native, an enzyme mutant
stays withheld, an ordinary kcat carries no warning, a genuine miss names no
prediction, every other hyphen still folds). The API's note and the CLI's
sentence for a prediction-only refusal are tested in
`aPredictionIsNotAMeasurement.test.ts` and `sixthRoundSurfaces.test.ts`.

Three tests in `Tests/test_literature_quality.py` stated the old floor and
were changed with it: the carbonic-anhydrase test now asserts the row is
passed over rather than set aside, and the two tests of a pool that is
implausible throughout use rows above 1e8 1/s, the only side of the kcat
range such a pool can now be on.

### Mutation table

Each fix was taken out again, one at a time, under `scripts/mutate.py`
(baseline green, 46 tests; 7 caught, 0 not caught, 0 indeterminate):

| mutation | result |
|---|---|
| T1: "polyhistidine" is no longer a name for a tag | caught |
| T2: a tag is read as a compound added to the assay again | caught |
| K1: selection's kcat floor is 1e-3 1/s again | caught |
| S1: a substrate's mutation clause is not blanked | caught |
| S2: "RNase" and "DNase" are read as RNA and DNA | caught |
| P1: predicted rows are dropped without being named | caught |
| D1: the hyphen after a stereo letter is folded away again | caught |

Reproduce with
`python3 scripts/mutate.py --set docs/mutations/adr-0183-what-the-resolver-reads-in-a-row.json`.
The set runs `test_heldout_followup.py` and the class of
`test_literature_quality.py` whose tests moved with the floor.

Each fault was also reproduced against the cached BRENDA page before the
change and re-run against it after:

| query | before | after |
|---|---|---|
| 1.13.12.22 km, kcat | tagged, no note; false "control" reason | same value, `a tagged construct ('N-terminal polyhistidine tag')` |
| 1.1.1.200 kcat | tagged, no note | `a tagged construct ('C-term tagged')` |
| 2.7.4.14 km ara-CMP | tagged/fusion rows set aside unnamed | `a fusion construct ('GST fusion')` named in `chosen_because` |
| 2.7.1.82 kcat | `implausible_withheld` | 0.00016 1/s with the slow-turnover note |
| 3.1.26.3 kcat | `implausible_withheld` | 0.0005 1/s with the slow-turnover note |
| 6.1.1.16 kcat | `variant_withheld (G57A)` | 0.09 1/s (ref 687743) |
| 7.2.2.13 kcat | bare `not_found` | `not_found` + `predicted_values` naming both rows |
| 2.7.4.14 km D-CMP | 1.1 mM (a dCMP row) | 0.02 mM (ref 694479, a D-CMP row) |
