<!-- Generated from main.tex by to_prose.py. The LaTeX source is the
     manuscript; this copy exists so wording can be edited comfortably and
     carried back by hand. Tables are tab-separated, figures are named but
     not reproduced, and no number here is checked by make_numbers.py. -->

## Abstract

Programs that fill kinetic models from BRENDA can return a constant measured on a mutant, a tagged construct or an altered preparation as if it were the unmodified enzyme's. How often a lookup returns such a row, and how often the commentary fails to say so, is not well documented. Three samples of enzymes, each drawn by a rule fixed before any page was fetched — 382 answerable queries on 39 enzymes, then 800 and 791 on 80 each, the last two registered in advance — were put to an exact organism-and-compound lookup, to keyword filters on the commentary, and to a rule-based resolver that reads it and either returns a row or refuses. The exact lookup returned a wrongly attributed row in 43 of 382 answers (11.3%, enzyme-clustered 95% interval 6.9–16.3), 14.6% and 13.15% in the later samples, and in over a third where several rows matched. A four-word commentary filter left 16 of 376 (4.3%) against the resolver's 17 of 368 (4.6%); no sample put the resolver ahead, and the most favourable interval caps any advantage at 2.25 percentage points. Adding tags and fusions to that filter reached 4 of 364 (1.1%). The labels are AI annotations of that same commentary, so these are rates of declared error: against SABIO-RK's independent hand curation of the same papers, 11 of 43 comparable rows (25.6%) were mutant or tagged where the commentary said nothing, all in that direction. Every rate is therefore a lower bound; the deciding information sits in the commentary. 6pt Keywords: enzyme kinetics; BRENDA; SABIO-RK; data quality; biocuration; metabolic modelling; benchmarking

## Introduction

A kinetic model of an enzyme needs numbers: a Michaelis constant Km, a turnover number kcat, sometimes an inhibition constant Ki. BRENDA collects such values from the literature (Chang et al., 2021; Hauenstein et al., 2026), and it is natural to let a program look them up. A BRENDA row holds a value, an organism, a compound, a reference and a free-text commentary. The commentary is often the only place that says the protein was a mutant, carried a tag, or was assayed with something unusual present. A program that skips it can return a real, correctly cited number that describes a different protein from the one intended.

I call this an attribution error: the value is a measurement of something other than what the user is assumed to want. It differs from measurement error and from variation between laboratories. It is hard to see afterwards, because the citation is genuine.

Table 1 shows one case. The page lists the rows of this query in ascending order of value, so a lookup that takes the first match returns the slowest mutant.

**Table 1.** One held-out query. kcat of tetraacyldisaccharide 4-kinase (EC 2.7.1.130) from Aquifex aeolicus for ATP. BRENDA has 18 matching rows, all from its reference 737675; four are shown.

| Value, s^-1 | Commentary | Returned by |
|---|---|---|
| 0.00035 | pH 8.5, 30 C, recombinant mutant D99N | exact filter (B2) |
| 0.47 | pH 8.5, 30 C, recombinant mutant S53A |  |
| 3.9 | pH 8.5, 30 C, recombinant wild-type enzyme | keyword filter (B3), Caterva |
| 3.9 | pH 8.5, 30 C, recombinant mutant S49A |  |

Caterva is an open-source program that builds enzyme-kinetics models and fills their constants from BRENDA. Its literature resolver applies a list of rules to the rows, then returns one real row or refuses and gives the reason. The study set out to test the claim that the resolver converts wrongly attributed constants into explicit refusals at a measured cost in coverage. The held-out data do not support that claim. Most of the improvement over an exact filter came from choosing a different row, not from refusing, and a one-line keyword filter improved as much. A second sample, with the comparator fixed in advance and the resolver repaired, gave the same answer (Section 5). A third, after a further round of repairs, found the resolver level with the keyword filter rather than behind it, and measured the one change made in response to the second sample: refusing a constant BRENDA holds only for an altered enzyme withheld four wrong answers in 791 queries at no cost in coverage, but on the rule the protocol fixed in advance it showed no difference, and it removed no error that had not already been disclosed (Section 5). What remains is a measurement: how often a lookup that ignores the commentary returns a wrongly attributed row, of which kinds, and how far simple reading helps.

I make no claim about the accuracy of the returned constants, the validity of models built from them, performance relative to machine-learning predictors, or databases other than BRENDA.

## Related work

Of the 24 works cited in this section, 13 were read in full, 10 were read as abstracts only because no full text was reachable, and one carries no abstract at all. The 13 read in full are Bekiaris et al. (2020); Domenzain et al. (2022); Geifman et al. (2017); Halling et al. (2018); Krishnan et al. (2025); Kroll et al. (2023); Kroll et al. (2024); Li et al. (2022); Rousset et al. (2026); Sanchez et al. (2017); Swainston et al. (2018); Wen et al. (2024); Wittig et al. (2018); for Li et al. (2022) the full text read was the preprint rather than the journal version, and the figures quoted from it below appear in both. Apweiler et al. (2005) is a two-page letter for which PubMed holds no abstract, so it is cited from its title and its authorship alone. Every figure quoted in this section comes from a full text; no number is quoted from an abstract.

**The hazard is known, and the published counts are large.** Groups that train predictors on BRENDA data handle mutants openly, and their papers carry the best available counts of how mutant-heavy the database is. Li et al. (2022) report that 22,723 of the 69,140 kcat entries they downloaded, or 32.9%, were classed as mutated by BRENDA itself, and they keep them on purpose, editing each wild-type sequence to match. Krishnan et al. (2025) find that 6,393 of 8,562 unique enzymes in their BRENDA-derived set, or 74.7%, are mutant forms. Kroll et al. (2023) go the other way and restrict their model to natural reactions of wild-type enzymes; Qiu et al. (2026) keep mutants. Kroll et al. (2024) report that one such model captured none of the variation among mutants outside its training data, and trace the cause to datasets that hold a wild-type enzyme together with its own mutants, so that a random split puts relatives on both sides: 67.9% of their test enzymes also appear in training. Rousset et al. (2026) show that simple baselines match or exceed published models when variants of one enzyme are pooled. No predictor is evaluated here.

**What automatic retrieval does with these rows.** The closest precedents build enzyme-constrained metabolic models. GECKO retrieves kinetic parameters from BRENDA by program and, where several entries matched, its first version took the maximum kcat, on the stated ground that it corresponds to the fastest-working enzyme (Sanchez et al., 2017); nothing in that rule is conditioned on the form of the enzyme, so where a mutant is the fastest entry it is the one selected. GECKO 2.0 retrieves the entries for non-mutant enzymes, 38,280 of them, and where the organism had none takes the value for the phylogenetically closest organism (Domenzain et al., 2022); the third version builds the same models from predicted turnover numbers where measured ones are missing (Chen et al., 2024). AutoPACMEN reads enzymatic data from several databases automatically and takes the arithmetic mean of whatever matched, with the median of all values as a default; the words mutant and wild-type do not appear in its paper, and it applies no criterion on the form of the enzyme at all (Bekiaris et al., 2020). SKiD, likewise, deliberately keeps both forms (Krishnan et al., 2025). So of the four, only GECKO 2.0 drops mutant rows: dropping them is not new, but it is not general practice either, and none of these pipelines was run here.

**The nearest precedent for the filter itself.** Rousset et al. (2026) infer variant status from BRENDA's free-text commentary with the words wild-type, mutant, mut and recombinant together with a substitution-code pattern, defaulting to wild-type where no word matches; that is the same construction as the keyword baselines evaluated here, and it yielded 21,032 provisional wild-type against 13,831 provisional variant entries. They also name the two ways it fails — a wild-type given a spurious mutation parsed out of a condition or a molecule name, and a mutant whose mutation was never written in a form the pattern matches, chiefly insertions and deletions — and report that about 1,500 entries stayed ambiguous and were settled by hand against 70 original publications, with a further 1,300 dropped because the recorded mutation could not be reconciled with the UniProt sequence. The failure modes of a commentary keyword filter were therefore already described before this paper; what was not measured is how often the lookup that such a filter guards returns a wrongly attributed value, and at what cost in coverage. Krishnan et al. (2025) parse mutant status from the same field by regular expression and give a separate caution: they tabulate 15 ways BRENDA's own mutation annotation fails to map onto a structure, affecting 1,501 kcat entries (6.7%) and 1,730 Km entries (6.0%), including entries curated with the wrong residue number. That 6 to 7% is a mapping-failure rate, not an attribution-error rate, and it is not the quantity measured here. None of these resources addresses tags, fusion constructs or altered preparations.

**Reporting standards.** The STRENDA effort asks authors to report the conditions a constant depends on (Gardossi et al., 2010), in a line of argument for uniform reporting of protein-function data that goes back at least to Apweiler et al. (2005), and STRENDA DB validates submissions (Swainston et al., 2018). Halling et al. (2018) audited reporting completeness directly and found that all 11 enzyme-function papers they sampled from two leading journals omitted at least one piece of information critical to reproducing the result; across the 100 most recent source papers of SABIO-RK, none stated an enzyme concentration, 22% named a Tris buffer without its counter-ion, and 11% gave no temperature. Their design — a small hand-audited sample backed by a fixed-checklist tally over a larger one — is the methodological precedent for the measurement reported here. EnzymeML carries measurements and conditions between programs (Range et al., 2022; Lauterbach et al., 2023). SABIO-RK stores experimental conditions with its entries (Wittig et al., 2018; Rey et al., 2026), and its curators have described how incomplete source papers can be (Wittig et al., 2014).

**Correctly attributed values also vary.** Assay medium changes measured values (van Eunen et al., 2010; Garcia-Contreras et al., 2012). Against maximal rates inferred in vivo, in vitro turnover numbers of Escherichia coli generally concur, with r^2 = 0.62 on a log scale and a root mean square difference of 3.5-fold (Davidi et al., 2016). An attribution error can be smaller than such differences.

**Abstention.** Selective prediction reports error together with coverage, because a system that refuses everything makes no errors (Geifman et al., 2017; Wen et al., 2024). I follow that practice.

**What is new.** Each piece of the problem has been stated before. That mutant entries are numerous was counted by Li et al. (2022) and Krishnan et al. (2025); that pooling an enzyme with its variants inflates a predictor's apparent accuracy was shown by Kroll et al. (2024) and Rousset et al. (2026); that a commentary keyword filter can be built, and how it fails, was described by Rousset et al. (2026); and dropping mutant rows before building a model was done by Domenzain et al. (2022). What none of them reports is the quantity measured here: the rate at which an automated BRENDA lookup returns a value attributed to the wrong form of the enzyme, broken down by the type of mismatch, together with the coverage given up by refusing instead. Of the 24 works read for this section, none measures it; the broader searches behind that claim are recorded in the repository, were few, and ran with one search tool unavailable, so the absence is evidence of a gap rather than proof of one.

## The resolver

Caterva is written mainly in Python, runs simulations on libRoadRunner (Welsh et al., 2023) and generates models in Antimony (Smith et al., 2009). Only its literature resolver is evaluated here. A query is an EC number, an organism, a compound and one quantity (Km, kcat or Ki). The resolver contains no learned component.

**Figure 1.** Decision flow of the resolver in its default configuration. White: steps. Orange: refusals, with the label the program returns. Blue: an answer. Steps that run only on request are omitted: narrowing to a named isoform, mutant or inhibition mode, and the cross-species answer. This is the resolver as the first sample ran it (commit d324f2e); two steps changed afterwards, and the third sample ran the changed version: the low-kcat refusal became a warning, and a refusal was added for a constant BRENDA holds only for an altered enzyme (Section 5). The candidate-paper step shown here was not exercised: the PubMed search was off in all three runs.

[figure image: fig1_resolver — not reproduced in this prose copy]

Figure 1 shows the order of the checks, and Table S7 in the supplement lists the rules. This section and Table S7 describe the version run on the first sample; Section 5 says what was changed for the second. In outline, rows with a predicted value are dropped. Rows whose commentary names a mutant or an isozyme are removed before a value is chosen, because substitutions are often made to change kinetics. A row that says nothing about its protein is kept, so an unlabelled mutant passes. The remaining rows are ordered by preference, for example native enzyme before constructs, and rows stating pH and temperature before rows that do not. Each preference applies only if it leaves a row. The median row of what remains is returned; it is always a real row. With an even number it is the lower of the two middle rows, with two exceptions: if the two come from one paper and differ only in pH, the one nearer pH 7.4 is taken, and if they differ by about a thousandfold, as a unit slip would make them, the one closer to the other rows is taken.

Tagged and altered preparations are thus disfavoured, not refused. If the only rows are of a His-tagged protein, one of them is returned.

A kcat outside 10^-3 to 10^8 s^-1 or a Km outside 10^-7 to 10^4 mM is set aside as implausible. These bounds are heuristics, and the lower kcat bound rejects real measurements (Section 5).

If no row matches the organism, the resolver refuses by default and names the organisms that have data. A user may opt in to other organisms, which must share at least a taxonomic class with the one requested. Outside advice on this point was divided. The default and the cut-off are the author's design choices.

An answer carries the value, unit, organism, reference, verbatim commentary, a plain-language reason for the choice and a log of the steps. Table 2 lists the refusals seen in the held-out run.

**Table 2.** Refusals in the held-out run (473 queries). Other labels exist for requests that were not made here.

| Label | Times | Meaning |
|---|---|---|
| cross_species_withheld | 91 | Rows exist only for other organisms, which are named |
| variant_withheld | 11 | Every matching row was read as a mutant or a named isozyme |
| implausible_withheld | 2 | Every matching value is outside the plausible range |
| not_found | 1 | No measured row was found. The program also returns this when rows exist but are all predicted values, as here, without saying so |

## Methods

**What was fixed in advance.** A protocol with the sampling rule, queries, policies B1, B2 and C, error classes and scores was committed to version control 13 seconds before the first page was fetched, by the repository's own clock. It is not registered elsewhere. Only those items are time-stamped before the data. The harness, the labels and the first scores entered version control together, more than 29 hours after the commit of the code that was run, so the repository cannot prove that labelling preceded scoring. The labelling guide was added later still. An earlier complete run exists; the audit in the repository found that it differs from the reported one in a single row identifier and in no decision. Section 14 lists the deviations.

**What is exploratory.** The protocol named no primary comparison, no hypothesis test and no correction for multiplicity. The restriction to answerable queries, the cluster intervals, the paired comparisons, the subsets, the sensitivity analyses and the keyword filters were all added after results were known. No correction was made and no p-value is given.

**Later samples.** The rest of this section describes the first sample. For the second and third, the comparator, primary outcome, sampling rule, labelling guide and scoring code were committed before the first page of each was read (Sections 5 and 5).

**Sample.** The population was the 8472 EC numbers in the enzyme index shipped with Caterva. EC numbers mentioned anywhere in the repository were excluded, leaving 7453. These were ranked by a hash of a fixed string and the EC number, and their BRENDA pages were read in that order. A page was eligible if Caterva's parser read at least 10 Km rows. Reading stopped at the 200-page limit, before the target of 40 eligible enzymes, giving 39 enzymes. That rule, not the hash, fixes what population every rate in this paper describes: enzymes with at least ten machine-readable Km rows on their BRENDA page, which is 39 of the 200 pages read here (19.5%) and 80 of 315 in each later sample (25.4%; the eligibility test there counted valued rows with page_reader.py rather than the resolver's parser, and the two keep rates are not distinguishable from chance). Enzymes with sparse kinetic literature, with kcat or Ki data but little Km data, or with pages this parser cannot read are under-represented by construction, and the rates here should not be read as rates over BRENDA as a whole. The pages found ineligible were not kept, so the eligible set cannot be re-derived from the repository.

**Queries.** For each enzyme and quantity, up to five organism–compound pairs were taken in hash order, spelled as on the page. This gave 382 answerable queries; 270 have one matching row and 112 have several. For each enzyme and quantity with data, one further query named a common organism without rows for that quantity. The correct response to these 91 unanswerable queries is no value.

**Policies.** Each is applied to the rows Caterva's parser yields, in page order.
- sep1pt
- B1, first hit: the first row whose compound name contains the requested name, for any organism.
- B2, exact filter: the first row whose organism and compound equal the request. It does not read the commentary.
- B3, keyword filter: B2 after dropping rows whose commentary contains "mutant", "mutation", "mutated" or "variant" (or a plural). It refuses if no row is left.
- B4: B3, also dropping substitution codes such as Y124C. It returned the same row as B3 for every query and is not shown separately.
- B5, construct filter: B4, also dropping "tag", "tagged", "fusion", "fused" and "immobilised".
- C, Caterva: the resolver of version 0.7.1 at commit d324f2e, with default settings and the PubMed search turned off.

B1 and B2 are in the protocol. B3 and B4 are post hoc: their rules were fixed in code before they were first run, but after the results for B2 and C were known. B5 is informed by the results: its extra words were chosen knowing which rows the resolver had missed. It shows what was reachable on these pages and is not a fair competitor. All are baselines written for this study, not measurements of existing tools.

On all 112 queries with several rows, the page lists the values in ascending order. B2 therefore returns the lowest matching value and B3 the lowest of the rows it keeps, whereas Caterva returns a median. The scores below judge what a row describes, not its value, and so do not see this difference.

**Default target.** A query does not say "wild-type". The labels assume that the user wants the natural, untagged enzyme in an ordinary assay. This is a convention of the study.

**Labels.** Every returned row, and every row matching a query's organism and compound, became a labelling task: 1044 in all. B3 to B5 can only return rows that were already labelled, so no label was added for them. A task showed the query and the text of one row, with no policy, resolver status, tool label or UniProt accession. An AI annotator, working from a written guide, marked whether organism and compound matched and gave the row one status:
- sep1pt
- variant: not the natural sequence (point mutant, deletion, insertion, truncation, chimera, fusion);
- tagged: the only stated alteration is an affinity or fusion tag;
- isozyme: the commentary names a specific isozyme, isoform or subunit form;
- altered: a non-standard assay or preparation that changes the constant, such as an immobilised or chemically modified enzyme, a co-solvent, an inhibitor or an activator;
- usable: wild-type, native or recombinant enzyme, only ordinary conditions, or no commentary;
- unsure.

The guide names fusions under both of the first two classes; the annotator filed GST fusions as tagged. The labelling was done twice (runs A and B) with the same guide. Run A is used unless stated.

**What the annotator was, and what it was told.** The annotator is an AI assistant, run twice as two independent annotators. Each sample's guide is quoted word for word in the repository, and paper/adjudication/make_provenance.py records, computed from those files rather than typed, the SHA-256 of each guide and of the instruction text inside it, the date the instructions were given, the number of tasks and labelled rows per run, and the measured agreement between the runs: for the first sample a 465-word prompt given on 24 December 2026, for the second 350 words on 26 December and for the third 452 words on 27 December. The annotator was shown the task identifier, the EC number, the enzyme name, the quantity asked, the organism and compound asked for, and the row's own organism, compound, value and commentary. It was not shown any policy's output, the resolver's status, Caterva's own row classifiers, which it was told not to call, the other run's labels, or which rows would later be drawn for adjudication. One field of that record is empty: no model identifier, version or date-stamp was captured at labelling time, and the repository does not supply one retrospectively. Tests/test_model_provenance.py fails if that field is filled with anything while the note still says nothing was recorded, and fails if the submission checklist marks the provenance item complete while it stands empty. Until the author supplies it, these rates are reproducible in their procedure and their prompt but not in their annotator, and that is a limitation of the benchmark rather than of its reporting.

All labels are provisional, and no human has adjudicated them. The protocol says that "a human biochemist's adjudication against the primary papers is required before any of these numbers is submitted to a journal". That has not been done. The rows a biochemist would have to read are prepared for all three samples in paper/adjudication/: 1077 of them, each with the row, the query, the commentary and, for 830 of the 1077, the paper it came from and a PubMed link. The 247 without one can be read only against the same commentary the labels came from, so adjudicating those cannot break the circularity described above; only the linked rows can, in an order fixed by the sample's seed and carrying no label, no arm and no reason for its being there. They are of three kinds. 627 decide a score, the third sample's 149 among them. 300 are rows every annotator called plainly usable, which this paper counts as correct answers and no one has checked; they are there because checking only the rows an arm got wrong measures the annotator's false positives and leaves the undeclared error – a silent commentary over a paper that says H48A – unmeasured except on the fraction of rows an independent curation can reach (Section 5, which finds that undeclared error on a quarter of 43 such rows). The remaining 150 audit annotator A, who carries every primary result and has been checked on nine rows. None of this is the adjudication; it is the work laid out so that it can be done, and by its own protocol this manuscript is not ready for submission until it has been.

**Labels and filters read the same words.** Of the 280 distinct rows labelled variant, 273 contain one of the words B3 looks for. The labels come from the commentary, so the benchmark largely measures whether a policy acts on what the commentary says. It cannot see a mutant the commentary does not mention. Of Caterva's 344 answers labelled usable, 89 have no commentary at all and only 43 say "wild" or "native". "Usable" means that nothing objectionable is written, not that the protein was wild-type. The error rates are therefore rates of declared attribution error, and they are lower bounds. The undeclared part is not wholly unknown: on the 43 rows whose primary paper SABIO-RK also curated, a quarter carry a tag or a mutation that the BRENDA commentary never mentions, and every one of those disagreements runs that way (Section 5).

**Scores.** An attribution error is a returned row labelled wrong organism, wrong compound, variant, tagged or altered. This is the protocol's class set, which counts tagged protein as a variant. The error rate is errors over queries answered. The later two samples changed this denominator to queries asked, which is the rate their protocols register, so the first sample's rates in Table 3 are not on the same scale as Tables 5 and 6; errors over queries asked for the first sample are in Table S8. Usable in the later tables is likewise a share of queries asked, where coverage below is a share of the queries that have a usable row – a denominator the later samples cannot form, because they labelled only the rows an arm returned. Isozyme-specific rows and rows with an unsure field are not counted as errors. Coverage is queries answered with a usable row over queries for which the page has one. A false refusal is a refusal where a usable row exists. Table S8 gives the results under other readings of these rules.

**Intervals.** The cluster bootstrap resamples the 39 enzymes (10 000 resamples). All cluster intervals come from one file, paper/results/heldout_followup.json, and share one set of resamples. Wilson intervals, which the protocol names, treat queries as independent and are given for the headline only. Errors sit in few enzymes, so for differences a bias-corrected and accelerated (BCa) interval and the range on leaving out one enzyme are also given.

## Results

### How often each policy returned a wrongly attributed row

**Table 3.** Held-out results on the 382 answerable queries (annotator run A; provisional labels). Cluster: enzyme-cluster bootstrap. B3 is post hoc. B5 was chosen knowing the results.

|  | B1 | B2 | B3 | B5 | C |
|---|---|---|---|---|---|
|  | first hit | exact | keyword | construct | Caterva |
| Attribution error, of answers | 174/382 | 43/382 | 16/376 | 4/364 | 17/368 |
| percent | 45.5 | 11.3 | 4.3 | 1.1 | 4.6 |
| Wilson 95% | 40.6–50.6 | 8.5–14.8 | 2.6–6.8 | 0.4–2.8 | 2.9–7.3 |
| cluster 95% | 38.1–53.0 | 6.9–16.3 | 1.9–6.9 | 0.3–2.3 | 1.9–7.9 |
| Enzymes with an error, of 39 | 35 | 18 | 10 | 4 | 9 |
| Coverage, of queries with a usable row | 198/354 | 325/354 | 346/354 | 346/354 | 344/354 |
| percent | 55.9 | 91.8 | 97.7 | 97.7 | 97.2 |
| cluster 95% | 48.1–63.7 | 87.1–95.7 | 95.8–99.4 | 95.8–99.4 | 94.8–98.9 |
| Refused, of 382 | 0 | 0 | 6 | 18 | 14 |
| False refusals | 0 | 0 | 2 | 3 | 2 |
| 6@lError classes among answers (a row can have more than one) |  |  |  |  |  |
| Wrong organism | 126 | 0 | 0 | 0 | 0 |
| Wrong compound | 40 | 0 | 0 | 0 | 1 |
| Protein variant, not merely tagged | 43 | 33 | 2 | 1 | 2 |
| Tagged or fused protein | 11 | 7 | 11 | 0 | 11 |
| Altered preparation or assay | 2 | 3 | 3 | 3 | 4 |
| Isozyme-specific (not an error) | 12 | 11 | 11 | 11 | 3 |

**Figure 2.** Error, coverage and paired differences on held-out answerable queries (annotator run A; provisional labels). (A) Attribution error among answers. (B) Coverage; the axis starts at 50%. (C) Difference in error on the queries both policies answered; left of zero favours the policy named first. Lines: enzyme-cluster bootstrap 95% intervals. Filled: all 382 queries. Open: the 112 with several matching rows. B1 is not drawn (45.5% error, 55.9% coverage).

[figure image: fig2_error_coverage — not reproduced in this prose copy]

An exact filter that ignores the commentary returned a wrongly attributed row in 43 of 382 answers (11.3%, cluster interval 6.9–16.3; Table 3, Figure 2). Where the page had several matching rows the rate was 38 of 112 (33.9%, 21.6–46.5). Of the 43 rows, 33 were variants, 7 tagged and 3 altered. A lookup that ignores the organism as well, B1, was wrong in 174 of 382 (45.5%), mostly on the organism.

Dropping rows that say "mutant" or a related word brought the error to 16 of 376 (4.3%, 1.9–6.9). Caterva's was 17 of 368 (4.6%, 1.9–7.9). Both raised coverage over B2, from 325 usable answers to 346 and 344, because they looked past the mutant to a usable row. Table S9 gives what each did with every kind of row B2 returned. Run B gives the same error counts for every policy.

### Paired comparisons

**Table 4.** Paired comparisons on queries both policies answered (post hoc; annotator run A; provisional labels). Coverage differences use all 354 queries with a usable row.

|  | B3 minus B2 | C minus B2 | C minus B3 |
|---|---|---|---|
| Answered by both | 376 | 368 | 367 |
| Both in error | 16 | 16 | 14 |
| Only the first in error | 0 | 1 | 3 |
| Only the second in error | 23 | 23 | 2 |
| Neither in error | 337 | 328 | 348 |
| Difference in error, points | -6.1 | -6.0 | 0.3 |
| cluster bootstrap 95% | -9.9 to -3.0 | -9.7 to -2.9 | -0.6 to 1.3 |
| BCa cluster bootstrap 95% | -10.5 to -3.3 | -10.3 to -3.2 | -0.6 to 1.3 |
| range, leaving out one enzyme | -6.4 to -5.2 | -6.2 to -5.0 | 0.0 to 0.6 |
| Difference in coverage, points | 5.9 | 5.4 | -0.6 |
| cluster bootstrap 95% | 2.5 to 10.0 | 2.1 to 9.2 | -2.0 to 0.8 |

The keyword filter reproduces the whole gain (Table 4). Against B2 the error fell by 6.1 points with B3 and by 6.0 with Caterva. The fate of B2's 43 errors is the same in number under both: 23 were replaced by a usable row, 4 were refused, and 16 were answered with another or the same erroneous row.

Between Caterva and the keyword filter no difference was detected. Caterva's error was 0.3 points higher, with an interval from 0.6 lower to 1.3 higher. Three queries were wrong only under Caterva and two only under B3. On the 112 queries with several rows the difference was 1.0 point, with a wider interval (-2.2 to 4.2). No margin of equivalence was set in advance, so this is an absence of a detected difference and not proof of equivalence. What the interval does bound is the size of any advantage: its lower end is -0.6 points, so an advantage larger than 0.6 points of attribution error is not consistent with this sample.

The differences from B2 come only from queries with several rows. That is by construction: with one matching row, a policy can only return it or refuse, and refusals leave the paired set. On the 270 single-row queries B2 was wrong on 5. Both B3 and Caterva refused 4 of those 5 and wrongly refused 2 usable rows; Caterva also refused 1 isozyme-specific row.

Taking the median matching row without reading the commentary gave 43 errors in 382, as many as B2. The gain is therefore not due to choosing a median instead of the first row.

### What remains

**Figure 3.** Kinds of attribution error among answers to the first sample's 382 answerable queries (annotator run A; provisional labels). One Caterva answer drawn as tagged is also a wrong compound. The mix moved in the later samples and this figure should not be read for them: tagged and fused rows were the resolver's largest class here, altered assays were 19 of its 40 errors on the second sample and 13 of its 15 on the third (Sections 5 and 5).

[figure image: fig3_classes — not reproduced in this prose copy]

The gain is confined to variants (Figure 3). Tagged rows rose from 7 under B2 to 11 under both B3 and Caterva, because the row that replaced a mutant was sometimes a tagged wild-type one. Altered rows went from 3 to 3 and 4.

Tagged and fused constructs are most of what is left, and the resolver misses them too. It is built to rank tagged rows last and to add a note when it returns one. Of its 11 tagged answers, 8 carried no note: the phrases "GST fusion" (4), "C-term tagged" (2) and "N-terminal polyhistidine tag" (2) were not recognised. For the last two the stated reason was wrong as well. It says that a row "with a His tag added" was passed over for "the same paper's control without it", but the row kept was itself the tagged one. The correctness of the stated reasons was not audited beyond this.

For 11 of Caterva's 17 errors the page had no usable row, so only a refusal would have been right. For the other 6 a usable row was there. They include a phosphorylated ribonuclease III (twice), a Dicer-2 assayed with its partner protein R2D2, and an enzyme from plants exposed to simulated acid rain. For B3 the split is 11 and 5.

The construct filter B5, whose words were picked with these rows in view, made 4 errors in 364 (1.1%) with the same 346 usable answers as B3. This shows that the words were there to be read. How B5 does on new pages is tested in Section 5.

### Refusals and their cost

B3 refused 6 of 382 queries and Caterva 14. For each, 2 refusals were false by the strict definition. Caterva's count depends on isozymes, which its rules remove but which the protocol does not call errors. If an isozyme-specific row counts as usable, 9 of its 14 refusals are false, against 2 of 6 for B3 – the 6 refused because only isozyme-specific rows matched, the 2 that are false under the strict definition, and one more where the row held back by the kcat bound is itself an isozyme row, and coverage is 95.3% against 98.1%. If it counts as an error instead, the error rates are 5.4% for Caterva and 7.2% for B3, and on the queries both answered they are equal (difference 0.0, -1.1 to 1.1). Neither reading favours Caterva on both measures.

The 14 refusals had these causes: only isozyme-specific rows (6), only mutants (4), the lower kcat bound (2), a mutation in the substrate read as one in the enzyme (1), and only predicted values (1).

The kcat bound is a design fault. It withheld the only value for ethanolamine kinase (0.00016 s^-1) and a value for Drosophila Dicer-2 that the page repeats in two further rows with partner proteins present (0.0005 s^-1). The pages hold 10 kcat rows below the bound that are not marked as mutants, from 4 EC numbers. The substrate mutation was G57A in a transfer RNA. B3 fails on the same row and on one more like it, for the same reason.

### Other checks

**Unanswerable queries.** Neither B2 nor Caterva returned a value for any of the 91 (0/91, Wilson 0.0–4.1%), and B3 cannot, since it only removes rows from B2. An exact filter thus refuses as well as the resolver when the organism has no data. B1 returned a value for all 91, by its definition.

**Wrong organism and wrong compound were hardly tested.** Queries use BRENDA's own spelling, so B2 and B3 cannot return either on an answerable query. Caterva can, because it accepts alternative names, and did once: a query for D-CMP was answered with a row for dCMP.

**Queries by the page rule.** Queries were drawn from the rows Caterva's parser yields, not from the page as the protocol says. The parser missed 172 of 3363 rows with a value. The headline does not count these as failures of Caterva, although the protocol says that parser failures count against it. An audit found 23 answerable queries that the page rule gives but that were never asked. They were run and labelled afterwards. On the 386 queries of the page rule (363 shared with the main run, plus the 23), errors were 46 of 386 for B2 (11.9%, 7.3–17.1), 18 of 381 for B3 (4.7%, 2.4–7.3) and 19 of 371 for Caterva (5.1%, 2.4–8.5). Caterva minus B3 was 0.3 points (-0.8 to 1.5). The 23 were labelled with a reworded guide, so this line mixes two guides. On those 23 alone, runs A and B counted 3 and 2 errors for B2, 2 and 1 for B3, and 2 and 0 for Caterva.

**How far apart the values are.** For the 23 queries where Caterva replaced an erroneous row of B2 by a usable one, the two values differ by at most 2-fold in 12 and by more than 300-fold in 6. Some pairs also differ in pH or temperature. For comparison, 66 queries have two or more usable rows; the spread among those has a median of 2.9-fold and exceeds 100-fold in 7. A usable label thus does not settle which value to use.

**Conditions are not scored.** The pH 7.4 rule decided 9 answers. For a Thermus thermophilus reductase it returned a kcat of 0.011 s^-1 at pH 7.5 where the same paper gives 0.96 at pH 9.5, and for deoxynogalonate monooxygenase 0.05 at pH 6.3 where the paper gives 1.83 at pH 9.8. Both count as correct here. For enzymes with an alkaline optimum the rule is hard to defend.

**Repeatability of the labels.** Runs A and B agreed on all fields in 1041 of 1044 tasks here, in 941 of 961 on the second sample and in 960 of 963 on the third. Every disagreement in all three, 26 rows in total, is on the row's status; the two runs never once differed on whether the organism or the compound matched. The second sample's 20 disagreeing rows are the weakest point of the three and are a fifth of a percent short of a clean sheet rather than a clean sheet. Both runs are the same kind of AI annotator with the same guide, so this shows that the annotator repeats itself, not that the labels are right.

### A second sample, with the comparator fixed in advance

**Design.** After the first results the resolver was changed to fix the faults listed above: tag and fusion phrases, the substrate mutation, the kcat bound, silent predicted values and the rows its parser missed. The first 39 enzymes were used to make those changes and cannot show whether they helped. A second protocol (paper/heldout2/PROTOCOL.md) was therefore committed 34 seconds before the first new page was fetched, by the repository's own clock. Labelling also narrowed: where the first sample labelled every row matching a query's organism and compound, the second and third labelled only the rows an arm returned (961 of the second sample's 1677 matching rows and 963 of the third's 1699). False refusals and "a usable row was available" are therefore not derivable for these two samples except among rows some other arm returned, which is why those lines of Table 3 are absent from Tables 5 and 6. It continues the same ranking from rank 201 to 80 eligible enzymes, which took 315 pages. Queries were drawn from the pages by a reader that shares no code with Caterva. The primary outcome was wrong answers per query asked, Caterva minus B3, so that a refusal is not wrong but also earns nothing. B5 was named as the stronger rival, to be reported beside the primary result. The words of B5 and the changes to Caterva both came from the first sample, so on new pages the two are on equal terms. The answers were committed before labelling, and the labels before scoring. The two annotators gave the same error verdict on 946 of 961 rows and the same three labels on 941 – the lowest agreement of the three samples, and 12 of the 15 verdict disagreements are rows Caterva returned. Two annotators worked apart. Each was four AI agents, each labelling a quarter of the rows. They saw no policy names and were told to open nothing but the guide and their rows. The AI assistant that ran them checked their tool logs and found that they complied; the logs are not in the repository, but the agents' own reports are. No human has checked these labels either. Deviations are listed in paper/heldout2/DEVIATIONS.md. At the evaluated commit the resolver carries a kcat below 10^-3 s^-1 with a warning when no faster row exists, instead of refusing it.

**Table 5.** Second sample: 800 answerable queries on 80 enzymes (annotator A; provisional labels). Rates are per query asked, in percent, with enzyme-cluster bootstrap 95% intervals. The first difference is the primary outcome.

|  | B2 | B3 | B5 | C |
|---|---|---|---|---|
|  | exact | keyword | construct | Caterva |
| Answered | 800 | 783 | 774 | 786 |
| Wrong | 117 | 30 | 19 | 40 |
| percent | 14.62 | 3.75 | 2.38 | 5.00 |
| cluster 95% | 10.63–19.07 | 1.93–5.94 | 0.89–4.41 | 2.36–8.37 |
| Usable, percent | 81.25 | 89.62 | 89.75 | 89.50 |
| Caterva minus it, wrong, points | -9.62 | 1.25 | 2.62 |  |
| cluster 95% | -12.81 to -6.70 | -0.51 to 4.15 | 0.51 to 5.70 |  |
| Caterva minus it, usable, points | 8.25 | -0.12 | -0.25 |  |
| cluster 95% | 5.47 to 11.31 | -1.02 to 0.75 | -1.12 to 0.61 |  |
| Caterva minus it, wrong where both | -8.52 | 0.00 | 0.26 |  |
| answered; cluster 95% | -11.60 to -5.78 | -0.72 to 0.74 | -0.38 to 0.92 |  |

**Primary result.** No difference from the keyword filter was shown, and the estimate is on the wrong side for Caterva (Table 5). It was wrong on 40 of 800 queries and B3 on 30. Under annotator B the counts were 40 and 34 (+0.75, -0.37 to 2.32). A review after scoring found nine labels of annotator B that contradict the row's own words; with them put right the counts are 36 and 30 and the difference is the same. The intervals are wider than the protocol expected (about 0.8 points either side). On the 191 unanswerable queries no policy returned a value.

**Against the longer filter Caterva did worse.** B5 was wrong on 19 queries, with as many usable answers. The interval for the difference excludes zero under both annotators and in every sensitivity analysis but one, the subset with several matching rows, where it reaches zero. It includes zero for the two other error measures: queries that both answered (0.26 points, -0.38 to 0.92) and errors not disclosed (below). It is a secondary comparison without correction for multiplicity.

**Why.** In a post hoc breakdown (paper/heldout2/posthoc.py, written after the scores were known), of Caterva's 40 errors B5 refused on 19, was wrong too on 17, and gave a row that was not wrong on 4. The difference is thus mostly one of policy: where every row is of a variant, a fusion or a tagged protein, Caterva returns one and B5 returns nothing. Of those 19 rows, 10 are the polymorphism described below, 6 fusion proteins and 3 tagged. By kind, Caterva's 40 errors were 19 altered assays or preparations, 17 variants and 4 tagged proteins, and B3's 30 were 17, 9 and 4. Caterva's own note disclosed the problem in 15 of the 40. Counting only errors that it did not disclose, it had 25 and B3 30 (-0.62 points, -3.43 to 2.71), and B5 19 (+0.75, -1.90 to 4.00). Neither is evidence of an advantage.

**One enzyme matters.** Ten of the 40 errors are rows of human methionine synthase reductase marked "variant I22/S175". This is a natural polymorphism, which the guide does not mention; several of the agents flagged it, and annotator B's agents split on it, five rows usable and five variant. B3 and B5 refuse such rows because they say "variant". In a post hoc analysis without that enzyme, Caterva and B3 were wrong equally often (30 of 788 each; difference 0.00, -0.72 to 0.70), and Caterva still more often than B5 (1.40, 0.35 to 2.62).

**The rate for the exact filter was reproduced.** B2 was wrong on 14.6% of queries (first sample 11.3%), and on 36.3% of the 267 with several matching rows (first sample 33.9%).

### A third sample: the repaired resolver, and the cost of refusing

**Design.** The second sample prompted a second round of repairs, and with them a change of default: where BRENDA holds a constant only for an altered enzyme – tagged, fused, truncated, chemically modified, immobilised, or a named variant – the resolver now refuses instead of returning it with a note. A third protocol (paper/heldout3/PROTOCOL.md) was committed before the first new page was fetched. Unlike the second sample, the third sample's labels and its scores entered version control in one commit, so the repository times the protocol and the scorer before the data but cannot show that labelling preceded scoring; no value in the summary file has changed since. It continues the same ranking from rank 516 to 80 eligible enzymes, which took 315 pages, and skips every EC number either earlier sample read. Six arms were run on each query: B2, B3 and B5 unchanged, C as the resolver now refuses, C+ with allow_altered alone, which reconstructs the answer given before this change – the same commit with that one opt-in, not a replay of the earlier release, which differs in the other repairs made since – and C++ with both opt-ins. The primary outcome was named as wrong answers per query asked, C minus C+, annotator A, with usable answers per query beside it, so that the gain and the cost of refusing are read together; the protocol forbids quoting one without the other. Two annotators again worked apart, four AI agents each, and the labelling guide gained one class for a sequence variant a row presents as natural, which the second sample had shown it lacked; it is counted as an error in the primary analysis and as usable in a named sensitivity analysis. The one correction made after the protocol was committed, and what was known when it was made, is recorded in paper/heldout3/DEVIATIONS.md. No human has checked these labels either.

**Table 6.** Third sample: 791 answerable queries on 80 new enzymes (annotator A; provisional labels). Rates are per query asked, in percent, with enzyme-cluster bootstrap 95% intervals. C+ reconstructs the answer the resolver gave before the refusal of Section 5, using the same commit with that one opt-in; the difference against it is the primary outcome. Wrong and usable do not sum to answered: a row labelled isozyme-specific or carrying an unsure field is neither, which is why C has two more usable answers than C++ while the two are wrong on the same queries.

|  | B2 | B3 | B5 | C | C+ | C++ |
|---|---|---|---|---|---|---|
|  | exact | keyword | construct | Caterva | altered | both |
| Answered | 791 | 778 | 774 | 765 | 769 | 789 |
| Wrong | 104 | 23 | 16 | 15 | 19 | 32 |
| percent | 13.15 | 2.91 | 2.02 | 1.90 | 2.40 | 4.05 |
| cluster 95% | 9.46–17.15 | 1.11–5.20 | 0.38–4.23 | 0.28–4.48 | 0.62–5.03 | 1.96–6.85 |
| Usable, percent | 84.45 | 92.79 | 93.17 | 93.55 | 93.55 | 93.30 |
| Enzymes with an error, of 80 | 41 | 11 | 6 | 6 | 8 | 16 |
| Wrong only under C, both answered | 4 | 4 | 4 | — | 0 | 0 |
| Wrong only under this arm, both answered | 77 | 8 | 5 | — | 0 | 0 |
| Wrong only under this arm, all queries | 93 | 12 | 5 | — | 4 | 17 |
| C minus it, wrong, points | -11.25 | -1.01 | -0.13 |  | -0.51 | -2.15 |
| cluster 95% | -14.99 to -7.77 | -2.25 to 0.25 | -1.28 to 1.02 |  | -1.19 to 0.00 | -3.58 to -0.99 |
| C minus it, usable, points | 9.10 | 0.76 | 0.38 |  | 0.00 | 0.25 |
| cluster 95% | 5.76 to 12.52 | -0.75 to 2.22 | -1.06 to 1.77 |  | 0.00 to 0.00 | 0.00 to 0.78 |
| C minus it, wrong where both | -9.54 | -0.52 | -0.13 |  | 0.00 | 0.00 |
| answered; cluster 95% | -13.08 to -6.21 | -1.79 to 0.72 | -1.32 to 1.05 |  | 0.00 to 0.00 | 0.00 to 0.00 |

**Primary result: no difference shown, and no cost in coverage under the primary labelling.** The rule withheld 4 of 791 answers. C+ returned all four, and the annotator called all four tagged, so the difference is -0.51 points of wrong answers per query (-1.19 to 0.00) with usable answers unchanged, 0.00 (0.00 to 0.00) (Table 6). Annotator B gives the same 15 and 19. The interval's upper end is exactly zero, and not by rounding: the difference is a count of whole queries over a count of whole queries, and in 5.13% of the 10,000 resamples no enzyme carrying one of the four is drawn, so the difference is exactly 0. The protocol fixed the reading of that case before any page was read – refusing is said to lower the error rate only if the interval excludes 0, and otherwise the result is "no difference shown" – so that is what this sample shows, and benchmark.py score now prints it in those words. What put 0 at the end of that interval is neither the sample's size nor the effect's: it is the number of enzymes the difference falls in. The four queries lie in 3 of the 80 enzymes (EC 2.5.1.34, 3.4.24.15 and 3.5.1.25), and a resample that draws none of k carriers from n enzymes returns exactly 0 however large the difference inside them is, with probability (1-k/n)^n: 4.7% for 3 of 80, above the 2.5% the 97.5th percentile needs, and 1.7% from 4 carriers, below it. So with the rule biting in three enzymes the pre-registered test could not have excluded 0 at any effect size, while the same four wrong answers spread over four enzymes could have; benchmark.py score now prints the carriers and that probability beside the verdict so the point is not lost again. More queries inside the same three enzymes would not have helped at all; more enzymes would, but not by a little: at this rule's rate of 3 carriers in 80, the mass at 0 averaged over the carrier count a fresh sample would draw falls below 2.5% only at about 153 enzymes, nearly twice this sample. What can be said is narrower and still worth saying: the rule withheld 4 answers that were wrong and cost no coverage at all, and a design that resamples enzymes cannot weigh a benefit confined to three of them.

**Two pre-registered secondaries narrow it further.** Errors the resolver did not disclose number 15 either way, a difference of 0.00 points (0.00 to 0.00): every one of the four carried a note saying the row measured a tagged enzyme, so what the rule changed is a disclosed answer into a refusal, not a silent error into a refusal. And in the registered sensitivity analysis that counts a tagged construct as usable, C and C+ are wrong on 15 queries each and C+ answers 0.51 points more usefully (-1.19 to 0.00 for C minus C+ on usable answers). The sign of the effect therefore turns on the question the design could not settle – whether an affinity tag alters the kinetics – and the honest summary is that this is a defensible default whose benefit this sample does not show, not a demonstrated reduction in error.

**What the rule addresses, and what the benchmark counts.** Of C's 15 remaining errors, 13 are rows the annotator calls altered, 1 a variant and 1 a wrong compound. One thing holds for every arm in Table 6: of the three clauses of the error predicate, the organism clause fires on none of the 963 labelled rows and the compound clause on one, so the arms are separated almost entirely by what the annotator called the row. That class is wider than this rule: the annotator's altered marks an assay or preparation that is non-standard – 0.45% cyclodextrin in six rows, 35% dimethylsulfoxide, an inhibitor present, a missing cofactor, iron in place of zinc, a complex with a partner protein – whereas the rule refuses a row whose enzyme is tagged, fused, truncated, chemically modified or immobilised. Passing each of the 15 commentaries through the detector itself (Tests/row_form.py, altered_enzyme) returns no reason for any of them, the one chimera among them included, which BRENDA names only as "FXIa/PKA4". So the rule did not miss a row it can read: it withheld all four it met. But the resolver is not only this rule, and two things follow that the detector's silence does not excuse. First, the resolver does make claims about this class elsewhere: its preference order (Table S7, and Tests/fallback_logic.py) prefers a row measured without an inhibitor or other effector, the same paper's control arm, the native enzyme over a named construct or modification, and a plain assay over one naming a cosolvent or detergent, and altered_enzyme itself carries a metal-substituted class that reads "cobalt-substituted" but not "Zn in acitve site [sic] changed to Fe". Second, on 4 of the 791 queries a row the annotator calls usable was in the matching set and C returned the altered one instead: B2, which reads no commentary at all, was right where C was wrong on EC 1.14.15.6 three times and on 3.5.1.25 once. The preferences are ranked, not absolute, and here they lost. What remains is therefore a class the rule disclaims and the resolver's wider preferences failed on, plus one row whose alteration is named in an abbreviation no word list will catch. The size of the class can be given rather than described: counting altered as usable, a reading no protocol registers and this paper adds post hoc, C is wrong on 2 queries of 791 (0.25%), B5 on 4, B3 on 9 and B2 on 91. A reader comparing C's 1.90% with a filter's should have both numbers.

**The gap behind the keyword filter closed.** On the second sample the resolver was 2.62 points worse than B5; here the difference is -0.13 points (-1.28 to 1.02), and -1.01 (-2.25 to 0.25) against B3. Those differences are small counts and are better read as such. Of the queries both arms answered, C alone is wrong on 4 and B5 alone on 5; against B3, 4 and 8; against B2, 4 and 77. Over every query asked, which lets a query one arm refused count for the other, the rivals' counts are larger – 5, 12 and 93 – and Table 6 gives both pairs, because reading the second for the first overstates the resolver's margin. "Level with B5" is a margin of one query in 791 on either reading. Neither interval excludes zero, so this shows no difference rather than an advantage, and these are secondary comparisons. But the deficit the second sample measured is gone on 80 enzymes neither earlier sample read. Part of that is sampling rather than repair: the allele class the guide gained for natural polymorphisms was applied to no row of this sample by either annotator, so the errors that supplied about half of the second sample's deficit against B5 (2.62 points, 1.40 without that one enzyme) are absent here rather than fixed, and the registered analysis that counts natural alleles as usable is accordingly identical to the primary one for every arm. Part of that is repair fitted to faults the second sample exposed, which is why a third sample was held out at all; it cannot be read as evidence that further repairs would help again.

**The other arms behave as before.** B2 was wrong on 13.15% of queries and on 36.0% of the 261 with several matching rows, in line with both earlier samples. C++, which also admits laboratory mutants, was wrong on 32 queries, 2.15 points more than C (-3.58 to -0.99 for C minus it) – but C++ differs from C in two opt-ins, so that is their joint effect and the primary outcome's -0.51 is part of it. Holding the altered-enzyme opt-in fixed and moving only the variant one, C+ minus C++ is -1.64 points (-2.96 to -0.61): the variant rule, which is older than this study, does avoid more errors than the altered-enzyme rule measured here, though neither contrast is registered and neither is corrected for multiplicity. The difference is one of refusing against answering rather than of choosing better among rows: all 17 queries where C and C++ differ are C refusals, and on the 765 both answered they return the same row 763 times, so "wrong where both answered" is 0.00 by construction and its interval, like the one for C minus C+ (the same row on 765 of 765), carries no information. That is unlike the same measure against B5, where the two arms return different rows on 87 of the 764 both answered and the zero is an estimate. Undisclosed errors are 15 either way. Every arm refused all 179 unanswerable queries.

**Repeatability of the labels.** The two annotators gave the same error verdict on 963 of 963 rows and the same three labels on 960, the highest of the three samples. As in both earlier samples, this shows that the annotator repeats itself, not that it is right.

### An independent curation of the same papers

Every rate above rests on labels read off BRENDA's commentary, and the protocol says a biochemist must check them against the primary papers. For part of the benchmark somebody already has. SABIO-RK curates enzyme kinetic data by hand from the same literature and records the form of the enzyme as a structured field rather than as free text: whether the entry is a wild type or a mutant, and a specification string that also names affinity tags and isoenzymes. Where SABIO-RK curated the same primary paper as BRENDA, two curation teams have read one paper, and this paper's labels can be scored against the other team's reading without any new expert.

Of the 450 primary papers behind the 1077 adjudication rows, SABIO-RK holds 49. Where it holds a paper, its entries were narrowed to the row's EC number and, where that left anything, to the row's organism. A paper for which every remaining SABIO-RK entry is an untagged wild type gives a clean verdict; one for which every entry is a mutant or a tagged construct gives a modified verdict; a paper for which SABIO-RK holds both forms settles nothing about which form BRENDA's row took, so 29 rows are recorded indeterminate and left out rather than guessed. Rows the annotator called altered are out of scope, because SABIO-RK's enzyme-form fields speak to the protein and not to the assay. That leaves 43 rows, from 24 papers, on which the two curations can be compared.

They disagree on 11 of the 43 rows, which is 25.6%, and on 6 of the 24 papers, which is 25.0%. The two denominators agreeing matters, because rows of one benchmark share a paper and one tagged paper could otherwise have produced four disagreements by itself. All 11 disagreements run the same way: the annotator called the row usable and SABIO-RK records the enzyme as tagged or mutant. Not one runs the other way.

The pattern in those 11 rows is the point. Their BRENDA commentaries read pH 8.0, 30°C, at 30°C, conjugated bilirubin, pH 7.2, 37°C — assay conditions and nothing else — or are empty, while SABIO-RK, having read the paper, records a His-tagged enzyme. One is sharper than silence: a row whose commentary states wild-type, pH 8.0, 30°C comes from a paper for which every SABIO-RK entry at that EC number and organism is a mutant or a tagged construct. So this is not the annotator making mistakes. The annotator was told to judge each row on its own text and it did; the text does not say. What the comparison measures is the floor beneath every commentary-reading policy in this paper, the resolver included: a modification the commentary never mentions is invisible to all of them, and no amount of care in reading the commentary can recover it.

Three consequences follow, and the first is the one that costs this paper most. Every error rate reported above is a lower bound. The labels and the policies read the same field, so a row whose commentary omits a tag is scored as a correct answer by both. On this overlap that omission affects a quarter of the comparable rows. B5's 1.1% and the resolver's rates are rates of declared attribution error and should be read as nothing else. Second, the gap is one-directional, so it does not threaten the comparison between policies, which is what the paired analyses measure: an undeclared tag is invisible to every arm equally. Third, it strengthens rather than weakens the case for refusing, because a policy that returns a value on a bare commentary is returning a value from exactly the rows this comparison finds to be unreliable.

What this instrument is not: it is not the adjudication, and it does not trigger the revision rule. It reaches a tenth of the papers, it speaks about a paper rather than a row, it cannot see assay alterations, and SABIO-RK can itself be wrong — a disagreement between two hand curations is not proof that this paper's reading is the wrong one. Forty-three rows is a small sample and the rate on it carries a wide interval. It is reported because it is the only check on these labels that does not depend on the author, because its direction is unanimous, and because it answers, on the rows it can reach, the question the Limitations section says is unanswered. It is built by paper/adjudication/fetch_sabiork.py and paper/adjudication/ground_truth_sabiork.py. SABIO-RK is licensed for non-commercial academic use and asks to be cited (Wittig et al., 2018; Rey et al., 2026); no SABIO-RK record is redistributed in the repository, and the fetch script is what makes this reproducible.

## Discussion

**How large an advantage the data rule out.** No sample was sized to show equivalence and
no margin was fixed in advance, so the honest summary of three null results is not "the policies are the same" but a bound on how large a real advantage could have hidden inside them. Each interval's lower end gives that bound directly. Against the one-line keyword filter the resolver's difference was +0.30 points (-0.6 to 1.3) on the first sample, +1.25 (-0.51 to 4.15) on the second and -1.01 (-2.25 to 0.25) on the third; against the extended filter, +2.62 (0.51 to 5.70) on the second and -0.13 (-1.28 to 1.02) on the third. So the most favourable of these intervals still caps any advantage at 2.25 points against the one-line filter and 1.28 points against the extended one, and on the second sample the resolver was worse than the extended filter by an interval that excludes zero. An advantage of the size that would justify fourteen ranked rules over four words is not among the possibilities these samples leave open; an advantage of a fraction of a point is, and no sample here could have resolved it.

**What the data support.** On the first sample's 39 pages, and in the same direction on the 160 enzymes of the two later samples, a lookup that matched organism and compound exactly but ignored the commentary returned a row for a mutant, a construct or an altered preparation in about one answer in nine, and in about one in three when it had several rows to choose from. Reading the commentary at all accounts for the whole measured gain. Looking for four words did as much as the resolver's full list of rules, within an interval of about a point either way. Anyone who takes values from BRENDA by program should at least do that, as some pipelines already do.

**What they do not support.** They do not show that Caterva's resolver is better than a keyword filter, and they do not show that it is equivalent to one. The second sample was drawn to give the repaired resolver a fair chance against a comparator fixed in advance, and it did not show an advantage either. The third, after further repairs, closed the deficit the second had measured but still showed no advantage: -0.13 points against B5 and -1.01 against B3, both intervals spanning zero. The claim the study set out to test fails. Against B2 only 4 of 43 errors became refusals, the keyword filter refused the same number, and where no usable row existed the resolver answered 11 times when it should have refused.

**What was not tested.** The resolver also does things this benchmark did not exercise. It resolves compound names other than BRENDA's spelling, accepts requests for a named isoform, gives a reason when it refuses a value from another species, and keeps a record of how each value was chosen. Whether any of these helps a user is unknown. In the one place where the stated reasons were checked, two were false. I list these functions as untested, not as advantages.

**Refusing cost little here.** In the first sample B3 and Caterva each refused 2 of the 354 queries that had a usable row, by the strict definition. For Caterva the cost was higher if isozyme-specific rows are acceptable, and its kcat bound rejected real values.

**Practical reading.** In the first sample the remaining errors were mainly tagged and fused proteins; in the second, altered assays, often with a detergent or other additive, were the largest class. Whether a tag matters depends on the enzyme. For aldose-6-phosphate reductase the two rows of one query, both of tagged enzyme, differ 202-fold. Counting tagged protein as an error follows the protocol, but a reader who does not mind tags should use the lower rates in Table S8. The findings suggest changes to the resolver: recognise fusion and polyhistidine tags, warn or refuse when only tagged rows exist, read what a mutation refers to, lower the kcat bound, and say when only predicted values were found. They were made after the first sample, and the second sample tested them (Section 5): errors were not fewer than the keyword filter's. The practical advice is therefore plain. Take B5's words and refuse when nothing is left, or, if an altered row is better than none, return it with its commentary in view. One caveat has to travel with that advice, and the attribution outcome cannot see it: BRENDA lists a page's matching rows in ascending order and a keyword filter returns the first that survives its words, so it returns the smallest surviving constant. On the third sample B3 and the resolver answered with different rows on 90 of the 764 queries both answered, and on the 87 of those where both values parse the resolver's is the higher in 67, the lower in 8 and the same number from a different row in 12 – 2.07-fold higher in geometric mean (median 1.62; the extremes are 0.0085-fold and 1867-fold). Against B5 the advice's own filter, the differing queries are 87, of which 84 parse: 64 higher, 8 lower, 12 equal, geometric mean 2.07. The ratio is pooled over three quantities that do not mean the same thing – a smaller Km is a tighter apparent affinity, not a slower enzyme – so for the claim about rate the kcat pairs have to be read alone: against B5 there are 32 of them, the resolver's value higher in 23 and lower in 3, 2.32-fold in geometric mean. For kcat, then, the filter is a systematic underestimate, and a modeller should read the whole matching set rather than any one row. These ratios are post hoc and descriptive (paper/heldout3/value_spread.py); no protocol registers an outcome about values, and the scores above judge what a row describes, not what it says. Section 7 takes that caveat apart.

## Which survivor is returned, and what the score cannot see

A lookup has two halves: deciding which rows are admissible, and deciding which admissible row to return. Every outcome in this paper measures the first. It asks what the returned row describes, never what it says, so two arms that admit the same rows and return different ones score identically. The comparison that matters most to a modeller is therefore partly invisible to it, and three referees of this manuscript raised that independently.

The halves can be separated, because the arms differ in both at once. B2, B3 and B5 return the first surviving row and the resolver prefers rows and then takes a median, so a difference between them confounds words with place. Running each filter twice on the first sample's pages – once returning the first survivor, once the median survivor, by the resolver's own convention of the lower of the two middle rows – holds the words fixed and moves only the choice. Both variants answer and refuse exactly the same queries, so nothing else can differ (paper/heldout/median_baselines.py; first sample only, because it is the only one that labelled every matching row rather than only the rows an arm returned).

**The first survivor is the smallest one.** Of the 111 first-sample queries whose matching rows carry more than one value that parses, every one lists them in ascending order; no matching set is in any other order. The consequence is arithmetic rather than empirical: the median survivor can never sit below the first, and it did not. Under B5's words the two variants return different rows on 29 of 364 answered queries, and on all 29 both values parse: the median is higher in 25 and equal in 4, never lower, 3.08-fold higher in geometric mean (median 2.17-fold; the largest is 1000-fold, a Km of 10^-6 against 10^-3 mM). Without any filter at all, B2 differs on 53 of 382, higher in 48 and equal in 5, 4.35-fold in geometric mean. A reader who takes a keyword filter's answer is taking the smallest constant that survives the words, and for kcat that is a slow enzyme.

**The attribution score does not reward it.** It costs, slightly, to take the median instead. Under B5's words the error count rises from 4 of 364 to 7 (1.1% to 1.9%); under B3's, from 16 of 376 to 20 (4.3% to 5.3%); under no filter it is 43 either way. Every added error is an altered row – an assay with an additive, an inhibitor or a missing cofactor – which is what a page's middle tends to hold once the plainly labelled mutants near the top are gone. So the smallest value is more often a cleanly described row, and an arm that reaches past it to a representative value pays for the reach on this scale. That is a trade the paper's outcomes cannot express, and it cuts against the practical advice of Section 6 as much as for it.

**How much of the score is the order, and how much the words.** An earlier draft of this section concluded from the paragraph above that part of the keyword filters' good attribution score is the page order rather than their words. One alternative pick does not support that, and the control it calls for is cheap: hold the words fixed and destroy the order. Under a uniformly random permutation of a page, a filter that returns its first survivor returns a uniformly random survivor, so the expected error rate is exact rather than simulated – the surviving rows of a query that are errors, over its surviving rows, averaged over queries. B2's error rate goes from 11.26% to 10.87%, B3's from 4.26% to 4.65%, and B5's from 1.10% to 1.56%; permuting the pages 200 times gives 10.91%, 4.62% and 1.59% in the mean, which is the arithmetic confirmed. The page order is therefore worth +0.39 points to B3 (-0.18 to 1.17) and +0.47 to B5 (-0.15 to 1.34), and with no words at all it is worth -0.39 to B2 (-1.56 to 0.85) – the real order is if anything slightly worse than a random one for a filter that reads nothing. Every interval covers zero. The words, by contrast, are worth 10.16 points on the real page order (B2 against B5) and 9.31 with the order destroyed, so nine-tenths of what the words buy survives the permutation. The earlier reading was wrong on magnitude: on the attribution scale the order is worth under half a point and the words about twenty times that. What the ascending order does bias is the value returned, not what the row describes, and that bias – threefold in geometric mean – is the paragraph above and stands. Post hoc; paper/heldout/order_permutation.py; first sample only, because it is the only one that labelled every matching row rather than the rows an arm returned.

Both findings are post hoc and descriptive. No protocol registers an outcome about values or about a median variant, the first sample's comparisons are exploratory to begin with, and neither variant was run on the later samples, where scoring one would need 15 more rows labelled. What they establish is narrow and worth stating plainly: on this evidence a keyword filter and the resolver are level on which rows they admit and are not level on which number they hand back, and only the first of those has been measured with a registered outcome.

## Limitations

- sep2pt
- Labels. They were made by an AI annotator, and no human has checked them. A systematic misreading would appear in both runs. The guide is in the repository (paper/heldout/labels/GUIDE.md), but for the first sample it was added after labelling and scoring. For the second it was fixed before the first page, and it proved silent on natural polymorphisms, which decide ten of Caterva's 40 errors.
- Shared words. Labels, keyword filters and the resolver all read the same commentary, which favours any policy that reads it. The size of the hidden error is now bounded on part of the benchmark: on the 43 rows whose primary paper SABIO-RK also curated, 11 carry a tag or mutation the commentary never mentions and no disagreement runs the other way, so every rate here is a lower bound (Section 5). On the other nine-tenths of the papers it is still unknown, and only reading the papers will close it.
- The annotator is not reproducible from this paper. Everything the repository can establish about the labelling is recorded in paper/results/model_provenance.json, computed from the files rather than typed: each guide and the instruction text inside it with their SHA-256, the dates, the prompt lengths, the per-run counts, what the annotator saw and what it did not, and the run-to-run agreement. One field is empty and cannot be filled from the data: no model identifier, version or decoding setting was captured at labelling time. A reader can therefore re-score the saved labels exactly and cannot re-derive them. That is a gap only the author can close, and the repository's tests refuse to let the submission checklist call it closed while the field stands empty.
- Only one annotator was audited row by row. After the second sample was scored, a review of the twenty rows the two annotators disagreed on found nine labels of annotator B that contradicted the row's own words, and adopting annotator A's reading in all nine moved B's counts from 40 and 34 to 36 and 30, leaving the difference unchanged (paper/heldout2/posthoc.py). Annotator A carries the primary result and was checked only on exactly those nine rows. No file-level audit of A exists for any sample.
- BRENDA is a secondary source. The commentary may be wrong or silent. No row was read against its own paper by anyone working on this paper; 43 were compared against a second team's hand curation of the same paper, and a quarter disagreed (Section 5).
- Post hoc comparison. In the first sample the keyword filters were specified after the main results were known, and on the same pages. The second sample removes this for B3. Its protocol is time-stamped only by the repository.
- Few enzymes. In the first sample the errors come from 18 enzymes under B2, 10 under B3 and 9 under Caterva; in the second from 43, 17 and 16, and 11 under B5 (post hoc, paper/heldout2/posthoc.py); in the third from 41, 11 and 6, and 6 under B5, with 8 of Caterva's 15 errors on one EC number, 1.14.15.6. Every interval in Tables 5 and 6 resamples enzymes, so the third sample's rates rest on six carriers. Another sample could give other rates, and no sample was sized to show equivalence.
- Under-specified queries. An EC number and an organism do not identify one protein. For 27 of Caterva's 344 usable answers, the page lists more than one UniProt accession for that EC number and organism. The annotator was not shown accessions.
- Error kinds not counted. The classes do not cover a different co-substrate, metal ion or binding site, or a value that is not the constant asked for. For E. coli phosphoribosylglycinamide formyltransferase 2 (EC 6.3.1.21), the Km for ADP is 0.036, 0.26 or 0.49 mM depending on the phosphate donor, and all count as usable. Three usable answers of Caterva are arguably another quantity, for example an apparent dissociation constant listed as a Km. A Km for one substrate is apparent unless the others are saturating, which was not checked.
- The parser shaped the first sample. Eligibility and queries depend on rows Caterva's parser could read, and all policies in the main run read its output. Pages found ineligible were not stored, so eligibility cannot be re-derived. The second sample was read by a separate reader.
- PubChem was unavailable during the run, so the resolver was not tested in its normal state. The same host refused this network address for the second and third samples too, and the PubMed search was off in all three, so no sample tested the resolver with its outside lookups working. Each run's run_meta.json records the refused requests.
- Simple baselines only. No existing pipeline and no other retrieval tool was run.
- No downstream test. I did not test whether any of these errors changes the result of a model.
- Repairs between samples. Each sample was read, faults were fixed, and the next sample tested the result. That is an honest sequence, but it means the resolver evaluated in Section 5 was shaped by the pages of the first two samples (Sections 4 and 5), and only the third sample's own 80 enzymes are held out from it. The improvement against the keyword filters across samples cannot be separated from that fitting.
- One change, measured one way. The refusal of Section 5 acts on 4 of 791 queries, in 3 of 80 enzymes. With the carriers that few, the enzyme-cluster interval ends at 0 whatever the effect size (Section 5), so the protocol's primary outcome could not have shown a benefit here – the constraint is the clustering, not the sample size. Two of its own secondaries point the other way, and the design cannot say which reading a user should prefer, because it does not measure whether a tag changes the constant.
- One author. The same person directed the software, the protocol, the baselines and the analysis.

## Conclusion

On 39 held-out BRENDA pages, ignoring the commentary led an exact lookup to a wrongly attributed row in 43 of 382 answers. Reading it at all removed most of these errors, and this accounts for the whole measured gain. A rule-based resolver showed no measurable advantage over a one-line keyword filter (difference 0.3 points, -0.6 to 1.3). After the attribution faults found were fixed, a second sample of 80 enzymes with the comparator named in advance again showed no advantage: the difference was 1.25 points per query asked (-0.51 to 4.15), and 0.00 (-0.72 to 0.74) on the measure used for the first sample. A longer keyword filter made fewer errors than the resolver, by refusing where the resolver answered. A third sample of 80 further enzymes, after another round of repairs, closed that gap without showing an advantage (-0.13 points against the longer filter, -1.28 to 1.02), and measured the repair itself: refusing a constant held only for an altered enzyme withheld 4 wrong answers in 791 queries with usable answers unchanged, all four of them tagged proteins, so that the sign of the result turns on whether a tag is counted an error, but the interval reaches exactly zero (-0.51 points, -1.19 to 0.00), which the protocol fixed in advance as no difference shown, and undisclosed errors were left exactly as they were. All rates need expert adjudication before they are relied on.

## Availability and reproduction

The data, labels, protocols, annotator prompts and analysis code for this paper are at https://github.com/smyanator/caterva under the Apache License 2.0, in the paper/ directory, alongside the resolver they evaluate. The repository's full commit history is kept rather than squashed, because the protocol commits that precede each held-out sample are what make the registration claims in Section 4 checkable. The resolver version evaluated on the first sample is 0.7.1, at commit d324f2e; on the second, commit 70b0011; on the third, commit 6ccc9c8. An archived snapshot of the repository at commit df8b99a is deposited at Zenodo under https://doi.org/10.5281/zenodo.25858868; that identifier resolves to this exact snapshot and is the one to cite, because https://doi.org/10.5281/zenodo.25858867 resolves instead to whichever version is latest and so does not fix what a reader sees. From the repository root, after make setup:

> verbatim P=.venv/bin/python # first sample: check out commit b59a985 first # held-out runs from saved pages and saved web answers P paper/heldout/run_heldout.py –offline –out replay P paper/heldout/run_supplement.py –offline –out replay # scores; these overwrite the saved files in paper/results P paper/heldout/score_heldout.py P paper/heldout/keyword_baselines.py P paper/heldout/followup_analyses.py # second sample: copy paper/heldout2 of the latest commit to DIR, # then check out commit 70b0011 P paper/heldout2/benchmark.py run –offline –data DIR P paper/heldout2/benchmark.py score –data DIR # third sample: copy paper/heldout3 of the latest commit to DIR, # then check out commit 6ccc9c8 P paper/heldout3/benchmark.py run –offline –data DIR # then return to the latest commit to score: the primary reading and the # clustering it prints were added to score after 6ccc9c8 P paper/heldout3/benchmark.py score –data DIR P paper/heldout3/value_spread.py –data DIR # development set: check out commit efd966e or earlier first. A later commit # added a thirteenth saved page, so a run at HEAD reads 13 where the figures # in S3 are the 12-page ones – and the script overwrites its saved files. P paper/benchmark/run_devset.py # guard removal: summary only, from the saved results P paper/experiments/run_ablation.py –summarize verbatim

Two files of the resolver were edited after the run, to parse each page once per lookup. Both held-out replays were repeated with the edited files (commit 11c4ae9) and gave the same decision on every line; only run times and network-request counters differed. The full guard-removal run was not repeated. Later commits change the resolver's decisions, so the results can be reproduced only at the commits named. Commands for the figures and the PDF are in paper/README.md, and paper/manuscript/NUMBERS.md gives the source of each number.

## Data attribution

Kinetic values, commentary and reference identifiers come from BRENDA (https://www.brenda-enzymes.org) and are used and redistributed under the Creative Commons Attribution 4.0 licence (Chang et al., 2021). Rows were parsed, selected and labelled for this study. BRENDA's authors have not endorsed this work.

## Use of AI in the research itself

AI is part of this study's method, not only of its writing, so it is described twice: reproducibly in Methods, and declared here. The held-out labels were made by an AI assistant run twice as two independent annotators. Section 4 gives the task, the fields shown and withheld, the blinding, the word count and date of each sample's prompt, and the agreement between the two runs; paper/results/model_provenance.json carries the SHA-256 of every prompt, computed from the files rather than typed. One field of that record is empty: the model identifier, version and settings were not captured at labelling time and are not supplied retrospectively, which the Limitations state as a reproducibility gap. No figure in this paper was generated by AI; every plot is drawn from the data files by the scripts named in paper/README.md.

## Declaration of generative AI and AI-assisted technologies in the manuscript preparation process

During the preparation of this work the author used an AI coding assistant in order to draft and revise the manuscript text, write the software and the analysis code, and produce referee-style reviews of earlier drafts. After using this tool, the author reviewed and edited the content as needed and takes full responsibility for the content of the publication.

## Supplementary material

## Rules of the resolver

Table S7 is drawn from the source at the commit run on the first sample (d324f2e). The code has further special cases within these rules.

**Table S7.** Rules applied by default to rows of the requested organism and compound, in order. From rule 3 to rule 13, a rule applies only if it leaves at least one row.S7

| Rules applied by default to rows of the requested organism and compound, in order. From rule 3 to rule 13, a rule applies only if it leaves at least one row.S7 |  |  |
|---|---|---|
|  | Rule | Detail |
| 3@l Table S7, continued |  |  |
|  | Rule | Detail |
| 1 | Drop unusable rows | Values the parser flags as impossible, and values whose commentary says they were predicted, docked or simulated. |
| 2 | Remove variants | Rows naming a mutant, a substitution code or an isozyme; a row that repeats a mutant's value from the same paper without saying so; a row whose UniProt accession is another enzyme filed under the same EC number. An isozyme that is the organism's only protein for the EC number is kept. If nothing is left: variant_withheld. |
| 3 | Plausible value | kcat within 10^-3 to 10^8 s^-1, Km within 10^-7 to 10^4 mM. No such rule for Ki. If every row is outside: implausible_withheld. |
| 4 | No inhibitor or effector | Rows measured without one before rows measured with one. |
| 5 | Control over treated arm | Where one paper measured with and without a compound, the row without it. An activating ion is the exception: the row with it is preferred. |
| 6 | Reversible Ki | Before inactivation constants (Kitz–Wilson). |
| 7 | Referenced rows | Before rows without a reference. |
| 8 | Labelled wild-type | Before an unlabelled row of the same paper under the same stated conditions. |
| 9 | Adult and native source | Adult before developing forms; enzyme from its own source before a recombinant or transgenic preparation in the same paper. |
| 10 | Overall reaction | Before the formation of one product, in the same paper. |
| 11 | Native enzyme | Before a construct, a modified or immobilised enzyme, or an assay with a co-solvent. |
| 12 | True Km | Before a half-saturation constant (K_0.5). |
| 13 | pH and temperature stated | Before rows stating one, then none. Three exceptions keep the other rows when those stating both are few or lie far from the rest. |
| 14 | Median row | With an even number, the lower of the two middle rows, unless they look like a unit slip, or come from one paper and differ only in pH, when the one nearer pH 7.4 is taken. |

Of Caterva's 368 answers, 299 were the only row left. In 45 the lower of two middle rows was taken, in 15 the median of an odd number, and in 9 the row nearer pH 7.4. The preference for the untreated arm acted in 6 answers and that for the native source in 3. One query, for betaine aldehyde and choline oxidase, was answered from a row that the parser had read without a compound name.

## Further held-out results

**Figure S4.** Few enzymes carry the errors. Answerable queries per enzyme (light grey), and those with an attribution error or a refusal (annotator run A; provisional labels). EC numbers in brackets. The 17 enzymes with no error under B2, B3 or Caterva and no refusal are not shown.

[figure image: fig4_per_enzyme — not reproduced in this prose copy]

**Table S8.** Sensitivity to the scoring rules, and the several-row subset (382 answerable queries unless stated; annotator run A; provisional labels). The protocol's formula, "returned rows with a non-usable label", read literally, is the fourth block.

|  | B1 | B2 | B3 | B5 | C |
|---|---|---|---|---|---|
| Errors over queries asked | 174/382 | 43/382 | 16/382 | 4/382 | 17/382 |
| percent | 45.5 | 11.3 | 4.2 | 1.0 | 4.5 |
| cluster 95% | 38.1–53.3 | 6.9–16.3 | 1.9–6.8 | 0.2–2.1 | 1.8–7.7 |
| Tagged rows not errors | 168/382 | 36/382 | 5/376 | 4/364 | 7/368 |
| percent | 44.0 | 9.4 | 1.3 | 1.1 | 1.9 |
| cluster 95% | 36.5–51.6 | 5.6–14.2 | 0.3–2.6 | 0.3–2.3 | 0.5–4.1 |
| Isozyme-specific rows errors | 182/382 | 54/382 | 27/376 | 15/364 | 20/368 |
| percent | 47.6 | 14.1 | 7.2 | 4.1 | 5.4 |
| cluster 95% | 40.1–55.1 | 9.6–19.3 | 4.3–10.3 | 1.9–6.6 | 2.7–8.7 |
| Unsure labels errors | 176/382 | 46/382 | 19/376 | 7/364 | 21/368 |
| percent | 46.1 | 12.0 | 5.1 | 1.9 | 5.7 |
| cluster 95% | 38.7–53.3 | 7.7–16.9 | 2.7–7.6 | 0.8–3.3 | 3.0–8.9 |
| Any label but usable an error | 184/382 | 57/382 | 30/376 | 18/364 | 24/368 |
| percent | 48.2 | 14.9 | 8.0 | 4.9 | 6.5 |
| cluster 95% | 40.6–55.6 | 10.3–20.2 | 4.9–11.3 | 2.4–7.9 | 3.8–9.6 |
| Coverage, isozyme rows usable | 206/364 | 336/364 | 357/364 | 357/364 | 347/364 |
| percent | 56.6 | 92.3 | 98.1 | 98.1 | 95.3 |
| cluster 95% | 49.0–64.1 | 87.7–96.1 | 96.2–99.5 | 96.2–99.5 | 92.3–97.8 |
| False refusals, isozyme rows usable | 0 | 0 | 2 | 3 | 9 |
| 6@lThe 112 queries with several matching rows |  |  |  |  |  |
| Attribution error | 73/112 | 38/112 | 15/112 | 4/102 | 16/105 |
| percent | 65.2 | 33.9 | 13.4 | 3.9 | 15.2 |
| cluster 95% | 55.0–74.8 | 21.6–46.5 | 6.2–20.9 | 0.9–7.8 | 6.2–25.0 |
| Coverage | 31/94 | 65/94 | 88/94 | 89/94 | 86/94 |
| percent | 33.0 | 69.1 | 93.6 | 94.7 | 91.5 |
| cluster 95% | 21.9–45.7 | 54.5–82.6 | 87.8–98.1 | 90.2–98.7 | 83.8–97.6 |

**Table S9.** What B3 and Caterva did with each kind of B2 result (382 answerable queries; annotator run A; provisional labels).

| B2 returned | Queries | Usable | Error | Refused | Isozyme-specific | Unsure |
|---|---|---|---|---|---|---|
| 7@lUnder the keyword filter (B3) |  |  |  |  |  |  |
| Usable row | 325 | 323 | 0 | 2 | 0 | 0 |
| Attribution error | 43 | 23 | 16 | 4 | 0 | 0 |
| Isozyme-specific row | 11 | 0 | 0 | 0 | 11 | 0 |
| Unsure label | 3 | 0 | 0 | 0 | 0 | 3 |
| 7@lUnder Caterva |  |  |  |  |  |  |
| Usable row | 325 | 320 | 1 | 2 | 0 | 2 |
| Attribution error | 43 | 23 | 16 | 4 | 0 | 0 |
| Isozyme-specific row | 11 | 1 | 0 | 7 | 3 | 0 |
| Unsure label | 3 | 0 | 0 | 1 | 0 | 2 |

**By quantity.** Errors were 19/185 (B2), 7/181 (B3) and 8/180 (C) for Km; 21/127, 7/125 and 7/119 for kcat; and 3/70, 2/70 and 2/69 for Ki. Four enzymes supply 11 of Caterva's 17 errors (Figure S4).

**Tool labels.** The protocol also asked for scores under Caterva's own row classifiers. They are circular for Caterva. They give 171/382 for B1, 40/382 for B2 and 9/368 for C, about half of C's rate under the annotator. Such labels should not be used to judge the tool that made them.

## Development set and guard removal

Neither experiment in this section is evidence about the rule this paper is about, and both say so below. They are here because the repository carries them and a reader may otherwise take them for support.

**Development set.** The resolver was built on 12 saved pages covering five enzymes. On the 413 queries those pages can answer, with rows judged by Caterva's own classifiers, B2 returned an error in 24 of 413 and Caterva in 1 of 392, and 8 of its 21 refusals were false, all from the plausibility range. The resolver was tuned on these pages and the labels are circular. The numbers are no evidence of performance.

**Guard removal.** The project records 232 edits that each remove one of its rules, with a test that should then fail. Not all are edits to the resolver: 215 patch source, 8 patch test code or its configuration and 9 patch documentation or metadata. The edit still applied for 218: 209 were caught, 8 were not and 1 gave no verdict. Four things qualify those counts. First, they are not a property of any one tree: the 232 were judged in six runs on 2026-12-24 and 2026-12-27, and each row's "applied" is its applicability when it ran – at this manuscript's commit 15 no longer apply, one of them a row the record counts as caught. Second, the project wrote both the edits and the tests, and what "caught" requires is that some test in the set's own command fail, not that the test the record nominates does. Third, one of the 8 not caught is recorded by the project as correctly not caught, so 7 are gaps. Fourth, and most limiting, 94 of the 209 fall in the two classes the record itself says are not kinetics errors – repository upkeep and model-analysis numerics – and only 31 fall in the six classes that name attribution errors of the kind this paper measures. One of those 31 concerns a protein variant carried as wild-type, and the edit that disables the variant filter for exact matches is among the 15 that no longer apply, so the experiment gives almost no evidence about the rule that matters most here.

## Deviations from the protocol

Table S10 lists, for the first sample, the seven entries of the repository's record and three further points that the record does not number.

**Table S10.** Deviations from the held-out protocol.S10

| Deviations from the held-out protocol.S10 |  |  |
|---|---|---|
| Deviation | What happened | Consequence |
| 3@l Table S10, continued |  |  |
| Deviation | What happened | Consequence |
| 3@lRecorded before any policy was run |  |  |
| *[2pt]
1. Failed connections | The first pass counted 82 failed attempts as pages read. The walk was repeated from the top with retries. | The final sample follows the ranking. Only Km row counts had been seen. |
| [4pt]
2. Pages that do not exist | BRENDA had no page for EC 1.14.2.2, which was counted as read and ineligible. | The audit later found four such numbers, not one, so 196 of the 200 pages had content. |
| [4pt]
3@lRecorded after the results were seen |  |  |
| *[2pt]
3. Queries drawn from parsed rows | Candidate pairs came from Caterva's parser, not from the page. The parser missed 172 of 3363 rows with a value and misread a cell in 25. | Favours C. Of 386 page-rule queries, 23 were never asked; 19 of the 382 asked are not page-rule queries. One asks for a garbled organism name and was kept. The 23, and 6 unanswerable ones, were run later. |
| [4pt]
4. Tagged and isozyme rows split off | The labelling guide and scorer gave them their own classes and left both out of the first headline, giving C 7/368 and B2 36/382. | The headline here restores tagged rows, as the protocol says. Table S8 has the other readings. |
| [4pt]
5. PubChem unavailable | PubChem, used to identify buffer compounds, refused the first request. The other 291 lookups were then not sent. | 45 C queries were affected, 44 of them answered. Whether any answer would change is unknown. |
| [4pt]
6. Annotators not independent | Both label sets come from the same kind of AI annotator. | Agreement is reported as repeatability only. |
| [4pt]
7. Supplement labelled with a reworded guide | The guide for the later queries was rewritten, not copied. It files fusions and isolated domains under "tagged", counts an apparent value in whole cells as "altered", and says that a mutation in the substrate is not an enzyme variant. Its annotator B was also told to work in reverse order and as a sceptical reviewer. | The headline counts variant and tagged alike, so the first change does not affect it. The two labels on which runs A and B differ may depend on the wording, and that difference is not a test of repeatability. The substrate wording was added after the main results. |
| [4pt]
3@lNot numbered in the repository's record |  |  |
| *[2pt]
8. Additional analyses | The protocol names pooled rates with Wilson intervals. The answerable-only headline, all cluster intervals, the paired comparisons, the subsets and the sensitivity analyses were added. | These are exploratory. For B2 and C the pooled and answerable-only error rates are the same. |
| [4pt]
9. Keyword filters | B3, B4 and B5 are not in the protocol. | Post hoc; B5 is informed by the results. |
| [4pt]
10. Code version not logged | The run did not record its commit. It was reconstructed from version control and an offline replay. | The replay reproduced every line except run times. |
