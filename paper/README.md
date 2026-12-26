# paper/

A manuscript about Caterva's literature resolver, with the data and scripts behind it.

**Status: provisional.** The held-out labels were made by an AI annotator and no human expert has adjudicated them. The work should not be submitted before that is done (list of rows to check: `results/heldout_for_adjudication.md`). The first sample's main comparison was chosen after the results were known; a second sample, with the comparator fixed in advance, has now been run and agrees with it. This is a small benchmark with a negative main result: suited to a preprint now, and to a specialist journal after adjudication, not to a top general journal.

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
| `heldout/followup_analyses.py` | all policies side by side: paired differences, cluster intervals, sensitivity lines, fates, refusals (post hoc) |
| `heldout2/` | the second sample: protocol, pages, saved web answers, every policy's answers, labels, `summary.md`, `posthoc.py`, `DEVIATIONS.md` |
| `results/` | all result files of the first sample |

## Reproduction

Run from the repository root after `make setup`. "Checked" says what was done while the manuscript was written.

| Result | Command | Checked |
|---|---|---|
| Ablation, summary from saved results | `.venv/bin/python paper/experiments/run_ablation.py --summarize` | re-run, output identical |
| Ablation, full run | `.venv/bin/python paper/experiments/run_ablation.py --force` | not re-run |
| Development set | `.venv/bin/python paper/benchmark/run_devset.py` | re-run, result files identical |
| Held-out run, offline | `.venv/bin/python paper/heldout/run_heldout.py --offline --out replay` | re-run at commit `11c4ae9`, identical except run times |
| Supplementary queries, offline | `.venv/bin/python paper/heldout/run_supplement.py --offline --out replay` | re-run, identical except run times and request counters |
| Scores and intervals | `.venv/bin/python paper/heldout/score_heldout.py` | re-run, output identical |
| Keyword filters | `.venv/bin/python paper/heldout/keyword_baselines.py` | re-run, output identical |
| Follow-up analyses (every cluster interval in the manuscript) | `.venv/bin/python paper/heldout/followup_analyses.py` | re-run, output identical |
| Second sample, answers, offline | at commit `70b0011`, with a copy of `heldout2/` as DIR: `.venv/bin/python paper/heldout2/benchmark.py run --offline --data DIR` | re-run, `queries.csv` and tasks identical |
| Second sample, scores | `.venv/bin/python paper/heldout2/benchmark.py score`, then `paper/heldout2/posthoc.py` | run |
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
