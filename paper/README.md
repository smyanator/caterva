# paper/

A manuscript about Caterva's literature resolver, with the data and scripts behind it.

**Status: provisional.** The held-out labels were made by an AI annotator and no human expert has adjudicated them. The work should not be submitted before that is done (list of rows to check: `results/heldout_for_adjudication.md`). The first sample's main comparison was chosen after the results were known; a second sample, with the comparator fixed in advance, has now been run and agrees with it. A third, also pre-registered, finds the repaired resolver level with the keyword filters rather than behind them, and measures the refusal introduced in ADR 0184. This is a small benchmark whose main result is still negative: suited to a preprint now, and to a specialist journal after adjudication, not to a top general journal.

## The finding

The work set out to test whether Caterva's resolver turns wrongly attributed constants (measured on a mutant, a tagged construct, an altered preparation, another organism or another compound) into explicit refusals at a measured cost in coverage. **The held-out data do not support that claim.**

On 382 answerable queries over 39 enzymes (annotator run A, enzyme-cluster bootstrap 95% intervals from `results/heldout_followup.json`):

| Policy | Wrongly attributed, of answers | Usable answers, of 354 possible | Refused (false) |
|---|---|---|---|
| B2, exact organism and compound, commentary ignored | 43/382 = 11.3% (6.9-16.3) | 325 | 0 (0) |
| B3, B2 plus: drop rows saying mutant, mutation, mutated or variant | 16/376 = 4.3% (1.9-6.9) | 346 | 6 (2) |
| Caterva 0.7.1 | 17/368 = 4.6% (1.9-7.9) | 344 | 14 (2) |

- Reading the commentary at all accounts for the whole measured gain. On these pages the resolver showed no measurable advantage over the keyword filter: Caterva minus B3 is +0.3 points (-0.6 to 1.3) on the 367 queries both answered. This does not establish that the two are equivalent.
- Tagged and fused proteins are most of what remains, 11 answers under each, and the resolver misses them too.
- B3 is post hoc: fixed in code before it was run, but after the other results were known. A further filter that also drops tag and fusion words (B5, 4/364) was chosen knowing the results.
- The labels come largely from the same words the filter looks for.

### The second sample

After those results the resolver was repaired, and tested on 80 new enzymes (800 answerable queries). Comparator, outcomes, sample rule, label guide and scorer were committed before the first page was read (`heldout2/PROTOCOL.md`). Annotator A, per query asked, from `heldout2/summary.json`:

| Policy | Wrong | Usable | Caterva minus it, wrong, points (95%) |
|---|---|---|---|
| B2 | 117/800 = 14.6% | 81.3% | -9.6 (-12.8 to -6.7) |
| B3 (primary comparator) | 30/800 = 3.8% | 89.6% | **+1.3 (-0.5 to 4.2): no difference shown** |
| B5, B3 plus substitution codes, tag and fusion words | 19/800 = 2.4% | 89.8% | +2.6 (0.5 to 5.7): Caterva worse |
| Caterva, commit `70b0011` | 40/800 = 5.0% | 89.5% | |

- On 19 of its 40 errors B5 refused: every row was of a variant, fusion or tagged protein, and Caterva returned one. Its notes disclosed 15 of the 40 errors.
- On queries both answered there is no difference to show: 0.0 points (-0.7 to 0.7) from B3 and +0.3 (-0.4 to 0.9) from B5. All 191 unanswerable queries were refused by every policy.
- Ten of the 40 are one enzyme's natural variant ("variant I22/S175"), on which the guide is silent and the annotators differ. Post hoc, without that enzyme, Caterva and B3 tie (30 each) and B5 is still better.
- The resolver has been changed again since, to name what these pages showed it missing. That is a repair, not evidence: these pages are now development data too.

### The third sample

The repairs the second sample prompted were tested on 80 enzymes again -- new ones, from rank 516 down, none read by either earlier sample -- and this sample also measures ADR 0184, which refuses a constant BRENDA holds only for an altered enzyme instead of returning it with a note. Sample rule, queries, arms, outcomes, label guide and scorer were committed before the first page was read (`heldout3/PROTOCOL.md`, commit `e790edd`); the one correction made afterwards, and what was known when it was made, is in `heldout3/DEVIATIONS.md`. 970 queries, 791 of them answerable. Annotator A, per query asked, from `heldout3/summary.json`:

| Policy | Wrong | Usable | C minus it, wrong, points (95%) |
|---|---|---|---|
| B2 | 104/791 = 13.2% | 84.5% | -11.3 (-15.0 to -7.8) |
| B3 | 23/791 = 2.9% | 92.8% | -1.0 (-2.3 to 0.3): no difference shown |
| B5 | 16/791 = 2.0% | 93.2% | -0.1 (-1.3 to 1.0): no difference shown |
| C, Caterva as it now refuses | 15/791 = 1.9% | 93.6% | |
| C+, C with `allow_altered` (the pre-0184 answer, reconstructed on this commit) | 19/791 = 2.4% | 93.6% | **-0.5 (-1.2 to 0.0): the primary outcome, no difference shown** |
| C++, C with both opt-ins | 32/791 = 4.1% | 93.3% | -2.2 (-3.6 to -1.0) |

- The resolver is no longer behind the keyword filters. On the second sample it was 2.6 points worse than B5; here the difference is -0.1 points, and -1.0 against B3. Neither interval excludes zero, so this shows no difference rather than an advantage -- but the gap the second sample measured is gone, and these 80 enzymes are new. Part of that is repair fitted to what the second sample exposed, which is why a sample was held out again.
- **The pre-registered primary outcome is -0.5 points (-1.2 to 0.0) at no cost in usable answers (0.0, 0.0 to 0.0), which the protocol's own rule reads as "no difference shown".** ADR 0184 withheld four of 791 answers. C+ answered all four, and the annotator called all four tagged, so refusing withheld four wrong answers and no usable one. The interval ends at exactly 0, and not by rounding: the difference is a count of whole queries, and in 5.13% of the 10,000 resamples no enzyme carrying one of the four is drawn. The protocol fixed before any page was read that refusing is said to lower the error rate only if the interval excludes 0, so this sample shows the rule costs nothing and leaves a benefit of this size unresolved. `benchmark.py score` prints that verdict itself, in `summary.json` under `primary_reading` and at the top of `summary.md`.
- **Two pre-registered secondaries agree.** Undisclosed errors, C minus C+: 0.0 points (0.0 to 0.0) -- C+ disclosed every one of the four, so measured that way the rule buys nothing and only changes a disclosed answer into a refusal. And in the registered sensitivity analysis that counts a tagged construct as usable, C and C+ make 15 errors each and C+ gives 0.5 points more usable answers: the sign of the effect turns on whether an affinity tag is taken to alter the enzyme. The honest summary is that ADR 0184 is a defensible default, not a measured reduction in error.
- Of C's 15 remaining errors, 13 are rows the annotator calls `altered`, one a variant and one a wrong compound -- but that class is wider than this rule. The guide's `altered` is a non-standard assay or preparation (0.45% cyclodextrin in six rows, 35% DMSO, an inhibitor present, a missing cofactor, iron for zinc, a complex with a partner protein); the rule refuses a row whose enzyme is tagged, fused, truncated, chemically modified or immobilised. Passing all 15 commentaries through the detector itself (`Tests/row_form.py`, `altered_enzyme`) returns no reason for any of them, including the one chimera, which BRENDA names only as "FXIa/PKA4". So the rule withheld every row it can read, and what is left is a class it does not address and the benchmark counts as wrong anyway.
- Every arm refused all 179 unanswerable queries. The two annotators gave the same error verdict on 963 of 963 rows and the same three labels on 960; what each says the guide does not settle is in `heldout3/labels/annotator_reports.json`.
- These labels are AI labels too. No human expert has adjudicated them, and the caveat on the first two samples applies unchanged here. `heldout3/for_adjudication.md` lists the 149 rows of the 963 whose labels decide a score -- every row labelled anything but a plain match, every row the two annotators labelled differently, and the four the refusal withheld -- first with no labels and no policy, then with both, so that a biochemist can check the result itself rather than the whole sample.

Name resolution, isoform requests, cross-species refusals with reasons and the provenance record were not tested. The manuscript makes no claim about the accuracy of constants, the validity of models, superiority to predictors, or databases other than BRENDA.

## Contents

| Path | What it is |
|---|---|
| `manuscript/main.tex`, `main.pdf` | the manuscript |
| `manuscript/NUMBERS.md`, `make_numbers.py` | source file and key of the numbers in it, and the script that checks them against `main.tex` |
| `manuscript/RESPONSE_TO_REFEREES.md` | each referee finding and what was done |
| `figures/make_figures.py` | draws the four figures from `results/heldout_followup.json` |
| `references.bib`, `related_work_notes.md` | bibliography and the notes behind Related work |
| `experiments/` | guard-removal ablation |
| `benchmark/` | development-set benchmark (circular labels) |
| `heldout/` | protocol, deviations, audit, saved pages, labels, runners, scorer |
| `heldout/keyword_baselines.py` | the keyword filters B3, B4 and B5 (post hoc) |
| `heldout/median_baselines.py` | the same filters taking the median survivor instead of the first, and the first sample's rates per query asked (post hoc) |
| `heldout/order_permutation.py` | holds each filter's words fixed and destroys the page order, to say how much of its score is each (post hoc) |
| `adjudication/REVISION_RULE.md` | what the adjudication is allowed to do to the paper, fixed before any row was read |
| `adjudication/make_provenance.py` | writes down, from the repository's own files, what the annotator was told and shown; leaves the model identifier for the author |
| `adjudication/fetch_sabiork.py` | downloads SABIO-RK's hand-curated entries for the primary papers behind the benchmark rows (cache not tracked; see the licence note in the file) |
| `adjudication/ground_truth_sabiork.py` | scores the AI labels against SABIO-RK's curated enzyme form, where both databases curated the same paper |
| `adjudication/build_packet.py` | the expert-adjudication packet for all three samples: the rows to check, blinded, with the paper each row came from |
| `adjudication/references.py` | the bibliography of a stored BRENDA page, by reference id |
| `adjudication/score_adjudicated.py` | reads a filled worksheet back: agreement with each annotator, and the undeclared-error bound |
| `heldout/followup_analyses.py` | all policies side by side: paired differences, cluster intervals, sensitivity lines, fates, refusals (post hoc) |
| `heldout2/` | the second sample: protocol, pages, saved web answers, every policy's answers, labels, `summary.md`, `posthoc.py`, `DEVIATIONS.md` |
| `heldout3/` | the third sample: protocol, pages, saved web answers, six arms' answers, two annotators' labels and reports, `summary.md`, `DEVIATIONS.md`, `for_adjudication.md` |
| `results/` | all result files of the first sample |

## Reproduction

Run from the repository root after `make setup`. "Checked" says what was done while the manuscript was written.

| Result | Command | Checked |
|---|---|---|
| Ablation, summary from saved results | `.venv/bin/python paper/experiments/run_ablation.py --summarize` | re-run, output identical. The set `docs/mutations/` had gained since the saved run (ADR 0183's seven mutations) was run on 2026-12-27, so the saved results cover every set again: 56 sets, 232 mutations, 209 caught, 8 not caught, 14 patches that no longer apply, 1 error |
| Ablation, full run | `.venv/bin/python paper/experiments/run_ablation.py --force` | not re-run |
| Development set | at commit `efd966e` or earlier: `.venv/bin/python paper/benchmark/run_devset.py` | re-run there, result files identical. The script's page set is a glob over `Tests/fixtures`, and `9702c50` added `brenda_2.7.11.24.html.gz` for the API server's tests, so a later run reads 13 pages where the saved results have 12. The manuscript's development-set figures are the 12-page ones |
| Held-out run, offline | `.venv/bin/python paper/heldout/run_heldout.py --offline --out replay` | re-run at commit `11c4ae9`, identical except run times |
| Supplementary queries, offline | `.venv/bin/python paper/heldout/run_supplement.py --offline --out replay` | re-run, identical except run times and request counters |
| Scores and intervals | `.venv/bin/python paper/heldout/score_heldout.py` | re-run, output identical |
| Keyword filters | `.venv/bin/python paper/heldout/keyword_baselines.py` | re-run, output identical |
| First survivor against median survivor | `.venv/bin/python paper/heldout/median_baselines.py` | run; post hoc, writes `results/heldout_median_baselines.{json,md}` |
| Adjudication packet | `.venv/bin/python paper/adjudication/build_packet.py` | re-run, same draw from the same seeds; overwrites `packet/` |
| Words against page order | `.venv/bin/python paper/heldout/order_permutation.py` | run; post hoc, writes `results/heldout_order_permutation.{json,md}` |
| Label provenance | `.venv/bin/python paper/adjudication/make_provenance.py` | run; writes `results/model_provenance.json` from the guides and label files |
| Ground truth, cross-curation | `.venv/bin/python paper/adjudication/fetch_sabiork.py <pmid file>` then `ground_truth_sabiork.py` | run; the fetch takes about half an hour at one paper every two seconds and caches, so the second run is instant |
| Follow-up analyses (every cluster interval in the manuscript) | `.venv/bin/python paper/heldout/followup_analyses.py` | re-run, output identical |
| Second sample, answers, offline | at commit `70b0011`, with a copy of `heldout2/` as DIR: `.venv/bin/python paper/heldout2/benchmark.py run --offline --data DIR` | re-run, `queries.csv` and tasks identical |
| Second sample, scores | `.venv/bin/python paper/heldout2/benchmark.py score`, then `.venv/bin/python paper/heldout2/posthoc.py` | run |
| Third sample, answers, offline | at commit `6ccc9c8`, the code these answers were produced by (they were committed at `00d1fd7`), with a copy of `heldout3/` as DIR: `.venv/bin/python paper/heldout3/benchmark.py run --offline --data DIR` | run; the saved HTTP answers replay without the network |
| Third sample, scores | return to the latest commit first -- the primary reading, the clustering it prints, the one-flag contrast and the altered-as-usable analysis were all added to `score` after `6ccc9c8`: `.venv/bin/python paper/heldout3/benchmark.py score --data DIR` | run |
| Third sample, how far apart the values are | `.venv/bin/python paper/heldout3/value_spread.py --against B3 --write` (also `--against B5`) | run; post hoc, registered by no protocol. Writes `paper/heldout3/value_spread.json`, which `make_numbers.py` checks the manuscript against |
| Third sample, the rows a human should check | `.venv/bin/python paper/heldout3/for_adjudication.py` | run; 149 of the 963 labelled rows decide a score |
| Figures | `python3 -m venv venv && venv/bin/pip install -r paper/figures/requirements.txt`, then `venv/bin/python paper/figures/make_figures.py` | run |
| PDF | `cd paper/manuscript && latexmk -pdf -interaction=nonstopmode main.tex` | run |
| Table of number sources | `.venv/bin/python paper/manuscript/make_numbers.py` | run, every value found in `main.tex` |

Notes

- `score_heldout.py`, `keyword_baselines.py`, `followup_analyses.py` and `run_devset.py` overwrite their files in `results/`.
- The held-out commands above reproduce the saved results only with the resolver that was evaluated. The resolver has been changed since, to fix faults this benchmark found (`CHANGELOG.md`, Unreleased), so check out commit `b59a985` first; run on a later commit they answer some queries differently.
- The version evaluated is commit `d324f2e`. `Tests/brenda_client.py` and `Tests/row_form.py` changed afterwards (see `results/heldout_code_provenance.json`).
- The full ablation edits source files and restores them, so it needs a clean checkout with nobody else working in it.
- `--out replay` creates a directory `replay/`; compare it with `paper/results/` and delete it. Without `--out` the saved results are overwritten.
- matplotlib is not a dependency of Caterva, hence the separate `venv/` (ignored by git).
- The PDF needs a TeX distribution with latexmk, natbib, booktabs, lineno, microtype and xurl.

BRENDA content is CC BY 4.0 (Chang et al. 2021, Nucleic Acids Res. 49:D498).
