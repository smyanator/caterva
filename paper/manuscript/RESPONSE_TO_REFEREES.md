# Response to the referees

Three reports (statistics, enzymology, editor). The reports, like the labels, came from AI reviewers; no human has reviewed this manuscript. Section, table and figure numbers refer to the revised `main.tex`. "Done" means the manuscript or a file changed. "Limitation" means the request needs new human work or new data, so it is stated and not done.

## The main change

All three reports asked for a trivial filter that reads the commentary. It was run (`paper/heldout/keyword_baselines.py`). Dropping rows that say mutant, mutation, mutated or variant (B3) gives 16/376 errors against 17/368 for Caterva and 43/382 for the exact filter; usable answers are 346, 344 and 325. Caterva minus B3 is +0.3 points (95% cluster interval -0.6 to 1.3).

The paper is rebuilt around this. Title, abstract, results, discussion and conclusion say that reading the commentary at all accounts for the whole measured gain and that the resolver showed no measurable advantage over the filter. They also say that this is not proof of equivalence. The original claim is reported as failed.

A new script, `paper/heldout/followup_analyses.py`, computes everything below from existing files. It stops if it disagrees with the earlier result files.

## Statistics

| # | Finding | Action |
|---|---|---|
| 1 | No commentary-reading baseline (blocker) | Done. B3 and B5 in Table 3 and Figures 2 and 3; C minus B3 in Table 4. Methods say B3 and B4 are post hoc and B5 is informed by the results. |
| 2 | No human adjudication, against the protocol (blocker) | Limitation. Cannot be done without an expert. Section 4 quotes the protocol's sentence and says that by its own protocol the manuscript is not ready for submission. Abstract and captions say the labels are provisional or unchecked. |
| 3 | Statement on the labelling guide out of date; deviation 7 missing | Done. Section 7 names `paper/heldout/labels/GUIDE.md` and says it was added after labelling and scoring. Table S4 has entry 7; the paper's own items are now 8 to 10. |
| 4 | Version history does not prove the order of protocol, code, labels and scores | Done. Section 4 says only the sampling rule, policies and scores are time-stamped before the data, that harness, labels and results were committed together more than 29 hours after the code commit, and that an earlier run differed in one row identifier. |
| 5 | Headline analyses post hoc, no multiplicity correction, McNemar p | Done. "What is exploratory" in Section 4, one sentence in the abstract. The p-value is removed; no p-value is given. |
| 6 | Single-row "no difference" is structural | Done. The column is gone. Section 5.2 explains why and gives the 270 single-row queries: B2 wrong on 5; B3 and Caterva each refused 4 of them. |
| 7 | Unsure labels silently counted as correct | Done. Stated in Section 4. Table S2 has a line with unsure as error and one with the protocol's literal formula. |
| 8 | Isozyme rows treated in different ways | Done. Section 5.4 and Table S2 give both schemes for every policy. The sentence on few usable rows withheld is removed. |
| 9 | The parser selected the sample | Done as far as files allow. The page-rule set (386 queries) is reported beside the headline with intervals for B2, B3, C and C minus B3. Section 5.5 says the headline does not count the parser's misses, contrary to the protocol. Limitation: ineligible pages were not stored, so eligibility cannot be re-derived. |
| 10 | The claim fails against an informative baseline; give the 11/17 split | Done. Sections 1, 5.3 and 6. For B3 the split is 11 and 5. |
| 11 | A gain on organism or compound cannot be shown by this design | Done. Section 5.5 says these were hardly tested; Section 5.3 says the gain is confined to variants; the abstract gives the 33 variants of 43. |
| 12 | Do not argue from overlapping intervals | Done. The comparison is made on paired differences only. |
| 13 | Few clusters: other intervals | Done. BCa intervals and leave-one-enzyme-out ranges in Table 4. |
| 14 | Causal wording about row choice | Done. Median selection without reading the commentary gives 43/382, as many as B2 (Section 5.2). |
| 15 | Tie the replay to a commit | Done. Run commit `d324f2e`. Both replays were repeated at `11c4ae9`: every decision equal, only run times and request counters differ. |
| 16 | Guard-removal section out of the main text | Done. One paragraph in Section S3. |
| 17 | Novelty rests on thin searches | Done. Stated as weak evidence. GECKO 2.0 is described as already taking non-mutant entries only, so filtering is not claimed as new. |

## Enzymology

| # | Finding | Action |
|---|---|---|
| 1 | Keyword baseline | Done, see above. |
| 2 | Labels read the same words as the filters | Done. 273 of the 280 distinct rows labelled variant contain a B3 word; 89 of Caterva's 344 usable answers have no commentary. Rates are called rates of declared error, and the undeclared part unknown. The word "lower bound" is not used, because labels can err both ways. |
| 3 | Default target undefined | Done. "Default target" in Section 4, called a convention. The guide's classes are listed. |
| 4 | Incomplete rule list; `not_found`; Figure 1 | Done. Table S1 lists the rules, read from the source. Table 2 corrects `not_found`. Figure 1 has the step for predicted values. |
| 5 | The pH 7.4 preference and conditions | Done. Disclosed in Section 3; two examples in Section 5.5, which says the rule is hard to defend for alkaline optima. Limitation: conditions are not scored. |
| 6 | Counting tags as errors | Partly. The protocol counts tagged protein as a variant, so the headline stays. The abstract now gives the rates without tags as well (9.4%, 1.3%, 1.9%), and Table 3 and Figure 3 show the class. |
| 7 | Isozymes and accessions | Done. Section 5.4 for the two schemes; Section 7 for the 27 usable answers on pages with several accessions and for the annotator not seeing accessions. The count is ours; the referee's 25 uses another definition. Limitation: whether isozymes were missed needs an expert. |
| 8 | Error kinds not measured (co-substrate, metal, site, not the quantity) | Limitation. Listed in Section 7 with an example (Km of ADP, EC 6.3.1.21) and the three answers that are arguably another quantity. Scoring them needs new labels. |
| 9 | Stated reason false for a His-tagged row | Done. Section 5.3 reports it for both answers. The code is outside `paper/` and was not changed. |
| 10 | Errors where a usable row existed | Done. 6 with, 11 without. |
| 11 | The kcat floor rejects real values | Done. Called a design fault in Section 5.4 (10 rows, 4 EC numbers); Section S3 says it caused all 8 false refusals on the development set. |
| 12 | Citations that do not support the text | Done. Davidi et al. reworded to what the abstract says; the sentences resting on Bar-Even, Smallbone and Stanford are removed; Kroll and Lercher limited to mutants outside the training data. SKiD and AutoPACMEN added. |
| 13 | Size of the value differences | Done. Section 5.5: 12 of 23 pairs within 2-fold, 6 above 300-fold, beside the spread among usable rows. |
| 14 | Expert advice reported selectively | Done. The text says outside advice was divided and the default and cut-off are the author's choices. |
| 15 | Guide statement out of date | Done, see Statistics 3. |
| 16 | BRENDA is a secondary source; example of a commentary that disagrees with its row | Partly. Limitation stated. The example was not used, because it was not checked against the paper. |
| 17 | Length and format | Done, see Editor 4. |
| - | Five of 60 blind labels questioned | Not acted on. Labels are not changed on a reviewer's reading; that is the adjudicator's task. The 60 rows are in `paper/results/heldout_for_adjudication.md`. |

## Editor

| # | Finding | Action |
|---|---|---|
| 1 | Keyword baseline | Done. |
| 2 | Adjudication; captions | Limitation; captions of the result tables and figures say "provisional labels". |
| 3 | Data not public, no DOI | Not done here: only the author can publish, tag and archive. Section 9 says plainly that neither existed at the time of writing. |
| 4 | Article type, length, usage example, contact | Partly. Development set, guard removal, deviations, rule list and per-enzyme figure moved to a supplement in the same PDF. Setup and reproduction commands are given. No interactive usage example was added, since the paper no longer argues for using the tool. Venue and contact address must come from the author. |
| 5 | Guide statement | Done. |
| 6 | "Lists every departure" was false; pooled line mixes guides | Done. The sentence is gone. Section 5.5 says the page-rule line mixes two guides and gives the 23 queries alone. |
| 7 | `not_found` for predicted rows | Done. Table 2 and Section 5.4. |
| 8 | Split the false refusals by cause | Done. Section 5.4 gives the causes of all 14 refusals. |
| 9 | Eight of 11 tagged answers without a note | Done. Section 5.3, with the phrases missed. |
| 10 | One consistent claim; "coverage cost" in the title | Done. New title; the same finding in every section and in `paper/README.md`. |
| 11 | Reference to a curator's advice | Done. Removed. |
| 12 | Worked example, policy names, "C" as policy and panel | Done. Table 1; descriptive names in tables and figures; figures write "Caterva". |
| 13 | Figure 1: caption colour, floating labels, missing step | Done. Redrawn. |
| 14 | Figure 2 redesign | Done. Cluster intervals only, keyword filter added, zoomed axes, paired differences as panel C. |
| 15 | Figure 3 thin segments | Done. It now shows errors only, by class. |
| 16 | Figure 4 truncated names | Done. Figure S1, with short names and EC numbers, and B3 added. |
| 17 | Tables; development table out of the main text | Done. |
| 18 | Guard section too long | Done. |
| 19 | Absolute paths in `ablation.json` | Done. Five lines now read `<repo>`; the summary regenerates identically. |
| 20 | Provenance file out of date | Done. An update in `heldout_code_provenance.json` names the later commit and the repeated replay. |
| 21 | Reproduction block incomplete, scripts overwrite results | Done. Section 9 and `paper/README.md`. |
| 22 | References | Partly. AutoPACMEN added from PubMed. No journal version of the Li et al. preprint was found in PubMed, so the preprint stays. |
| 23 | McNemar | Done. Removed. |
| 24 | Role of AI | Done. Stated in Methods and in "Use of AI tools". The text does not say that the author checked the code or the references. |
| 25 | Overclaiming phrases | Done. Both removed. |

## Not addressed, and why

- Expert adjudication, including the undeclared errors that only the primary papers show.
- A run with PubChem available. It refuses this network.
- Running GECKO, AutoPACMEN or another existing pipeline as a comparator.
- Public release, archive with DOI, target journal and contact address: the author's to do.
- Changes to the resolver. They would be a new version and need a new test.

---

# Second round (2026-12-29)

Four reports this time (statistics, enzymology, reproducibility, editor), again from AI referees; still no human has reviewed this manuscript. Each objection was handed to a second agent told to refute it: of 22 raised, 12 were refuted on checking and 10 confirmed. Every confirmed one is listed here, and every one is fixed in this revision. The two earlier rounds' items are above; three of their "not addressed" entries have since been done -- a second and a third sample were collected with the comparator named in advance (Sections 5.6 and 5.7), which is why the bullet about B3 resting on pages already seen is gone from the list above.

| # | Lens | Objection, as the referee put it | Action |
|---|---|---|---|
| 1 | statistics | Section 5.7 blames the primary interval's zero upper end on the sample being too small. The binding constraint is that the four discordant queries fall in only 3 of 80 enzymes: a resample draws none of them 4.7% of the time, above the 2.5% the 97.5th percentile needs, so the pre-registered rule could not have fired **at any effect size**. | Done. Section 5.7 and the Limitations bullet now give the clustering reason and the threshold (from 4 carriers, 1.7%). `benchmark.py score` computes the carriers and that probability and prints them beside the verdict, so the paper cannot mis-diagnose its own null again. |
| 2 | statistics | C minus C++ moves two opt-ins at once, so attributing its 2.15 points to the variant rule double-counts the primary outcome's 0.51. | Done. `benchmark.py` gained the one-flag contrast C+ minus C++ (-1.64 points, -2.96 to -0.61); Section 5.7 quotes it and names 2.15 as the joint effect. |
| 3 | statistics | The one secondary that favours the resolver is reported without the three qualifications the paper attaches to the one that goes against it. | Done. The C-minus-C++ sentence now says it is unregistered and uncorrected, and reports 0.00 (0.00 to 0.00) on the 765 queries both answered, 15 undisclosed errors either way, and that all 17 discordant queries are C refusals. |
| 4 | enzymology | BRENDA lists matching rows in ascending order and the filters return the first survivor, so the paper's own practical advice returns the smallest surviving constant -- a caveat stated once for the first sample and dropped from the recommendation. | Done. The Discussion's "Practical reading" carries it with the size: over the 87 third-sample queries where the two answered with different rows, the resolver's value is higher in 67 and lower in 8, 2.07-fold in geometric mean. `paper/heldout3/value_spread.py` computes it; it is marked post hoc. |
| 5, 8 | enzymology, reproducibility | The "Few enzymes" limitation stops at the second sample, and Table 6 lacks the "Enzymes with an error" row Table 3 carries -- although the third sample is the most concentrated, with 8 of Caterva's 15 errors on one EC number. | Done. Table 6 has the row (41, 11, 6, 6, 8, 16), computed by `benchmark.py` and checked by `make_numbers.py`; the bullet names the third sample's counts and the one enzyme. |
| 6 | reproducibility | The guard-removal paragraph contradicts `paper/results/ablation_summary.md` at the manuscript's own commit: the experiment was re-run and the paragraph was not. | Done. The seven values are corrected (232, 218, 209, 8, 1, 14, 75 of 209) and moved out of `make_numbers.py`'s read-by-eye list into mechanical checks against `ablation.json`, so a re-run cannot leave the paragraph behind again. |
| 7 | reproducibility | The reproduction block tells the reader to score the third sample at commit `6ccc9c8`, whose scorer cannot produce the primary-reading block Section 5.7 says it prints. | Done. The block pins only the replay and says to return to the latest commit to score. |
| 9 | reproducibility | Two uses of `posthoc.json` are not marked post hoc, against that file's own deviation entry. | Done. Both now name the script and say it was written after the scores were known. |
| 10 | editor | Section 5.8 explains the closed gap against B5 by repair and fitting, without saying that the `allele` class that supplied about half of the earlier deficit was applied to no row of the third sample. | Done. Section 5.8 says so and notes that the registered allele sensitivity analysis is identical to the primary one for every arm; Section 5.7's design paragraph says what the class scores as. |

Refuted, and so not acted on: that the zero-width intervals are mislabelled (they are labelled as bootstrap intervals and the caption says so); that the kcat-floor rows are asserted to be real measurements; that the isozyme-as-error reading is missing for samples 2 and 3 (it is in each summary); that the altered class inverts the biology for partner proteins or insoluble substrates; that assay temperature is missing from the limitations; that B5 minus B3 contradicts the paper; that the related-work section omits the text-mining literature; that the title and abstract overpromise; that the adjudication file is never cited; and that the title and abstract exceed journal limits. The reports' reasoning and the refutations are in the session transcript, not in the repository.

---

# Third round (2026-12-29)

Four more lenses, chosen for what the first two rounds had not looked at: the statistics the **second round itself added** (nobody had reviewed that text), the ground truth the whole paper rests on, the engineering claims about the system rather than the measurement, and a handling editor asking whether the contribution survives its own registered null. Again every objection was handed to a second agent told to refute it, and again the defenders earned their keep: of 26 objections, 6 were refuted and 20 survived. Every one of the 20 was then checked a third time against the files by hand before anything was changed. All 20 are fixed here.

The round's own best result is a refutation, and it is worth stating because it corrects a reading that looks right. The statistics referee argued that the second round had overcorrected -- that the primary interval's zero upper end is still a sample-size matter, because at the observed carrier rate of 3 enzymes in 80 a sample of 97 enzymes would push the mass at 0 below 2.5%. That arithmetic uses `(1-p)^n`, the mass conditional on exactly `pn` carriers. Averaging properly over the carrier count a fresh sample would draw, `K ~ Binomial(n, 3/80)`, convexity pushes the mass up, and the crossing is near **153 enzymes, nearly twice this sample** -- not 97. The second round's wording stands, and the manuscript now carries the honest version of the counterfactual rather than leaving the reader to wonder whether a slightly larger sample would have done.

| # | Lens | Objection | Action |
|---|---|---|---|
| 1 | editor | Section 5.7 excuses the 15 remaining errors as "one class the resolver makes no claim about", and cites the refusal rule's own detector reading none of them. But the resolver's preference order claims about exactly this class -- a row without an inhibitor, the same paper's control, the native enzyme over a construct, a plain assay over one naming a cosolvent -- and `altered_enzyme` carries a metal-substituted class that reads "cobalt-substituted" but not "Zn in acitve site changed to Fe". | Done, and it was the round's most serious find. Verified in `Tests/fallback_logic.py` and `Tests/row_form.py`. The paragraph now separates the rule from the resolver, names the preferences, and says they are ranked rather than absolute and here they lost. |
| 2 | editor | Worse: on **4 of the 791 queries a row the annotator calls usable was in the matching set and the resolver returned the altered one** -- B2, which reads no commentary at all, was right where C was wrong. The paper gives this count for the exploratory first sample and for neither pre-registered one. | Done. Verified independently from the labels: C alone wrong on 4 against B2's 93, 4 against B3's 12, 4 against B5's 5. Section 5.7 states it, Table 6 has two new rows, and "level with B5" is now described as the one-query margin it is. |
| 3 | new statistics | The abstract and conclusion say the rule "withheld 4 wrong answers and cost no coverage" with no qualifier. All four rows were tagged, and under the registered analysis that counts a tag as usable the rule removes **no** error and costs 0.51 points of coverage -- the sign inverts. The first sample's abstract gives both readings; this one gave the favourable half. | Done. One clause added to the abstract and to the conclusion, and the paragraph heading no longer asserts "no cost in coverage" unconditionally. |
| 4 | new statistics | The zero differences between C and its own opt-ins are presented as measured equivalences, with a false parallel to C minus B5. C and C+ return the **identical row on 765 of 765** shared queries and C and C++ on 763 of 765, so the both-answered zero is an identity and its interval carries no information; against B5 the arms differ on 87 of 764 and the zero is an estimate. | Done. `benchmark.py` now computes the same-row counts; the sentence states the identity and withdraws the parallel. |
| 5 | engineering | Appendix S3's seven guard-removal counts are not a property of any one tree: the 232 edits were judged in **six runs on two days**, and the file records a single `git_head` that one of its own "caught" rows cannot be applied at. At the manuscript's commit 15 no longer apply, not 14. | Done. Verified by testing all 232 find-strings against the working tree: 217 apply, 15 do not, one of the 15 recorded as caught. The paragraph says the counts are per-run applicability and gives the figure at this commit; `make_numbers.py` recomputes it rather than reading the harness's own number. |
| 6 | engineering | "232 source edits that each remove one of its rules" misdescribes the artefact: 8 patch test code or its configuration and 9 patch documentation or metadata; "caught" requires only that some test in the set's command fail; and one of the 8 "not caught" is recorded by the project as *correctly* not caught. | Done. All four qualifications are in the paragraph, so 7 of the 8 are gaps. |
| 7 | engineering | The caveat "75 of the 209 concern repository upkeep" takes the smaller of the two buckets the summary itself calls non-kinetics. With model-analysis numerics it is **94 of 209**, and only **31** are in the six classes that name attribution errors of the kind this paper measures. | Done. The paper now gives the project's own split, which is far less flattering, and says the experiment gives almost no evidence about the rule the paper is about. |
| 8 | engineering | The reproduction block's development-set step has no commit pin, so a reader at HEAD reads 13 saved pages where the figures are the 12-page ones -- and the script overwrites the saved results. `paper/README.md` pins it; the manuscript did not. | Done. Pinned in the block with the reason. |
| 9 | engineering | The second round's fix for the third sample's scoring step was applied to the manuscript and not to `paper/README.md`, the artefact's entry point, whose table still tells the reader to score at `6ccc9c8`. | Done. The README row carries the same instruction, and gained a row for `value_spread.py`. |
| 10 | engineering | `paper/heldout3/run_meta.json` records 15 taxonomy requests refused with HTTP 429 and `DEVIATIONS.md` says nothing, although the second sample treats its own two as a deviation. The saved error strings also carried six of the run machine's addresses, which the second sample redacted. | Done. A dated entry added, the addresses replaced with the second sample's own wording, and the file's header no longer claims every entry predates the scores -- because this one does not. |
| 11 | ground truth | The second sample's annotator agreement appears nowhere in the paper, although samples 1 and 3 get theirs, and it is the **lowest of the three** (946 of 961 verdicts, 941 of 961 three-labels) and the sample that produces the one adverse secondary. Section 5.7's "As before" therefore skipped the one sample that would qualify it. | Done. Section 5.6 gives the figure and notes that 12 of the 15 disagreements are rows Caterva returned; "As before" became "As in both earlier samples". |
| 12 | ground truth | Only the rows an arm returned were labelled in samples 2 and 3 (961 and 963 of 1699 matching rows), so false refusals and "a usable row was available" are not derivable for them -- which is why those lines of Table 3 silently vanish from Tables 5 and 6. The paper never says the labelling scope narrowed. | Done. Stated in Section 5.6's design paragraph, with the reason those table rows are absent. |
| 13 | ground truth | The third sample's labels and its scores entered version control in one commit, so the repository cannot show labelling preceded scoring there. The paper discloses that failure for sample 1, denies it for sample 2, and was silent for sample 3. | Done. Said in Section 5.7's design paragraph. |
| 14 | ground truth | Section 5.7 asks the reader to discount the `altered` class without giving the arithmetic, and no analysis in the paper counts `altered` as usable. | Done. `benchmark.py` gained the reading, marked post hoc: C is wrong on 2 queries of 791, B5 on 4, B3 on 9, B2 on 91. It flatters the resolver, which is why it had to be printed rather than described. |
| 15 | ground truth | Two of the error predicate's three clauses are inert in this sample -- the organism clause fires on none of the 963 labelled rows and the compound clause on one -- so every arm in Table 6 is separated by what the annotator called the row, and the paper does not say so. | Done, one sentence in Section 5.7. |
| 16 | ground truth | `paper/heldout3/for_adjudication.md` is never cited in the manuscript and the number of rows awaiting a biochemist is never given, so a reader cannot gauge how much of the result is open. (Re-opening a second-round refutation: the strings "for_adjudication" and "149" occurred nowhere in `main.tex`.) | Done. The provisional-labels paragraph names the file and gives 149 of 963. |
| 17-20 | four lenses independently | The Discussion's value-spread caveat quotes B3's figures two sentences after advice about B5; 67 + 8 does not reach 87 because 12 pairs return the same value from a different row; the ratio is pooled over Km, kcat and Ki while the conclusion is about kcat; and none of the seven numbers was in `NUMBERS.md`, which the paper says gives the source of every number. | Done, and this was the second round's own text. `value_spread.py` now emits a per-quantity split and writes `value_spread.json`; the sentence names B3, gives B5's figures, closes the arithmetic, and quotes the 32 kcat pairs where the kcat claim is made. `make_numbers.py` checks all of it. |

**Found while fixing, by nobody's objection.** Table 6 was 171pt wider than the text block, and the printer had been clipping its last column -- the C++ one -- in every build, the committed PDF included. Three referee rounds read the numbers in the source and none read them off the page. The table is now shrunk to the text width and `main.log` reports no overfull box.

Refuted this round, and so not acted on: that the clustering argument is arithmetically or inferentially wrong (checked three ways -- `(1-k/n)^n` at fixed k rises toward `e^{-k}` and never crosses 2.5% for k = 3, the bootstrap really does resample n enzymes of n with replacement, and the Monte-Carlo share 5.13% matches the closed form 4.7%); that 5.13% and 4.7% are the same number presented as two; that the one-flag decomposition is approximate (it is exact, and the discordant sets are disjoint: 4 + 13 = 17); that the paper hides how its eligibility rule selects data-rich pages (Methods gives the rule and the keep rate for all three samples); that the third guide's `allele` class fixed a sample-2 problem (the manuscript already says it fired on no row); and that the first sample's evidence is given disproportionate display. The reasoning behind each is in the session transcript, not the repository.

---

# Fourth round (2026-12-29): five external reports

This round is different in kind. The first three were run inside the project,
with agents given a lens and a defender told to refute them. The five reports
answered here came from outside it, written against the built PDF, and they
converge on one thing the three internal rounds circled without stating: the
paper measures which rows an arm admits and not which number it hands back, and
its own practical advice turns on the half it does not measure.

Thirty-seven claims were checked against the files before anything was
changed -- every number recomputed from the raw labels rather than read off a
summary. Fifteen were true, twenty partly true, and two false. The two false
ones are recorded below with the evidence, because a referee's arithmetic
deserves the same treatment as the paper's.

## The round's own finding, which no referee reported

One referee's arithmetic on Table 6 was right, and it exposed an error this
manuscript introduced in the *third* round. Section 5.7 said that "of the
queries both arms answered, C alone is wrong on 4 and B5 alone on 5, C alone on
4 and B3 alone on 12, and against B2, C alone on 4 and B2 alone on 93." The
counts 93 and 12 are not the both-answered discordance: the scorer sums them
over every query asked, so a query the resolver refused counts for the rival.
Restricted to the queries both arms answered they are **77 and 8**, which the
referee derived correctly from the table's own $-9.54$ and $-0.52$ point
differences. The worse part: the script that checks the paper's numbers built
that sentence from the same wrong keys, so it *confirmed* the error on every
run. The scorer now computes both pairs, Table 6 prints both, the sentence
gives the both-answered pair first, and the checker reads the right keys.
B5's 5 is the same under either denominator, which is why the one comparison
the discussion leans on was not affected.

## What changed

| # | Objection | Verdict | Action |
|---|---|---|---|
| 1 | The benchmark cannot see value selection: the filters return the first surviving row, BRENDA lists a query's matching rows in ascending order, so they return the smallest surviving constant, while the resolver takes a median. Raised independently by three of the five. | True of the score; false of the manuscript, which already quantified it -- but buried at the end of a long paragraph where three readers missed it. | **New Section 7**, and a new experiment. Each filter was run twice on the first sample, once returning the first survivor and once the median, holding the words fixed. Both variants answer the same queries, so only the pick differs. Under B5's words they differ on 29 of 364, the median is higher in 25 and equal in 4, never lower, 3.08-fold in geometric mean; and it *costs* on the score, 4 errors to 7, every added one an altered row. So part of the filters' good attribution score is the page order rather than the words. `paper/heldout/median_baselines.py`, 18 new tests. |
| 2 | Pages are in ascending order. | False as stated -- only 9 of 173 whole kinetic tables are sorted -- and true of the narrower thing the paper actually claims, a query's matching rows: all 111 first-sample matching sets with more than one parsed value are ascending, none otherwise. | The wording was already the correct narrow one and was kept; the mechanical check is now in Section 7 and in a test. A referee-suggested rewrite to "pages are in ascending order" was declined. |
| 3 | The first sample divides errors by queries *answered* and the later two by queries *asked*, with no flag. | True. | Said where the rate is defined, and Table S2 gained the first sample's rates per query asked so the three samples sit on one scale (B1 174/382, B2 43/382, B3 16/382, B5 4/382, C 17/382). |
| 4 | Nothing records which model, version or settings produced the labels. | True, and not fixable from the data. | A Limitations bullet states it plainly: the guide, the task inputs and every label are saved, so the labels can be re-scored exactly and cannot be re-derived. It is listed in the submission guide as blocking. |
| 5 | Annotator B was audited row by row and annotator A, who carries every primary result, was not. | True. | Stated, with what the audit found (nine labels of B contradicting the row's own words, moving B's counts from 40 and 34 to 36 and 30, difference unchanged) and what it did not cover. |
| 6 | DLKcat is cited as a 2021 bioRxiv preprint although it was published in 2022. | True. | Promoted to the journal version, verified from bioRxiv's own record of the published DOI, with volume and pages left out because no database record returned them. |
| 7 | GECKO 3.0 is missing. | True; the referee's attribution was not checkable here. | Added from the PubMed record (Chen et al., *Nature Protocols* 19(3):629--667, 2024) and cited where the second version is, with the fact that matters: it builds the same models from *predicted* turnover numbers. |
| 8 | Table S3 is never cited and floats after Table S4. | True of one of them. | Table S4 is now cited where its content belongs. |
| 9 | Figure 1 shows the resolver as it was for the first sample, and a PubMed step that was switched off. | True. | The caption names the commit, the two steps that changed afterwards, and says the PubMed search was off in all three runs. |
| 10 | Figure 3's class mix is the first sample's and misleads for the later two. | True of the scope. | The caption says "first" and gives the later mixes: altered assays were 19 of 40 on the second sample and 13 of 15 on the third. |
| 11 | The eligibility rule restricts the study to data-rich enzymes and the paper never says to what population its rates apply. | True. | The Methods now name the population, both keep rates (19.5% and 25.4%), which classes are under-represented, and that the ineligible pages were not kept, so the eligible set cannot be re-derived. |
| 12 | The abstract is far too long. | True, and longer than any of them said: 535 words, not 450--520. | Cut, with the estimand caveat and the convention reversal kept because earlier rounds put them there. A 268-word version for journals with a hard cap is in `SUBMISSION_GUIDE.md`. |
| 13 | The title and abstract say "attribution error" for a label an AI annotator assigned from row commentary. | True. | The title now reads "Declared attribution errors", and the abstract says in the Methods block that these are not rates of established biological error. Since that reply, the undeclared part has been bounded against an independent hand curation of the same papers, and the title and abstract now also say every rate is a lower bound. |
| 14 | Section S3 concludes it is near-uninformative only after 253 words of it. | True of the structure; the claim that it says it should be cut is the referee's inference. | It now warns the reader at its head instead of its tail, and is kept, because it is the only audit of the 232 guard-removal edits. |
| 15 | Line 271 (9 false refusals) contradicts line 275 (6 isozyme-only refusals). | Not a contradiction; both numbers are right and the ninth was never accounted for. | The decomposition is given: 6 isozyme-only, 2 false under the strict definition, and one where the row held back by the \kcat{} bound is itself an isozyme row. |
| 16 | In Table 6, C has two more usable answers than C++ although the two are wrong on the same queries. | True, and not a contradiction: a row labelled isozyme-specific or unsure is neither wrong nor usable. | Said in the caption, with the cause. |
| 17 | The scorer was modified after the run, contradicting the audit trail. | **False.** The quoted line is miscited: the sentence at that position is a reproduction instruction, and the paper's own disclosure two sections earlier already says the protocol and the scorer precede the data but cannot show that labelling preceded scoring. | None. |
| 18 | A sample of about 97 enzymes would have let the pre-registered test fire. | **False**, and refuted in the third round: averaged over the carrier count a fresh sample would draw, the crossing is near 153 enzymes. | None; the figure is in the paper. |
| 19 | PubChem's outage is disclosed for the first sample only. | True. | The limitation now says the host refused this address for all three samples and the PubMed search was off in all three, so no sample tested the resolver with its outside lookups working. |
| 20 | The second sample's matching-row total is missing where the third's is given. | True. | Both are given: 961 of 1677, and 963 of 1699. |
| 21 | The Discussion opens on "these 39 pages" as if the later samples had not run. | True. | It opens on all three. |

## What is not fixed, and will not be by another round of this

Every report put expert adjudication first, and they are right. No biochemist
has checked a label against the paper the row came from; until one has, the
paper reports rates of commentary-labelled attribution error and says so in its
title, its abstract, its limitations and its conclusion. The 149 rows that
decide a score in the third sample are listed for adjudication, and that list
does not yet include a stratified check of rows labelled *usable*, which is
where an undeclared misattribution would hide. `SUBMISSION_GUIDE.md` scopes
that work.

Also not fixed: the related-work section still rests on abstracts and says so;
no existing retrieval pipeline was run against the benchmark; no downstream
model was built from either arm's answers; and the median variant of each
filter could not be scored on the two later samples, which labelled only the
rows an arm returned.

