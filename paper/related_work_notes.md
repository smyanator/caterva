# Related work and prior-art map

Working notes for the paper whose claim is:

> Automated retrieval of enzyme kinetic constants from curated databases
> silently mis-attributes them (protein variants as wild-type, wrong compound,
> wrong organism, assumed assay conditions); a provenance-gated resolver that
> abstains converts those errors into explicit refusals at a measured cost in
> coverage.

Citation keys refer to `paper/references.bib` (69 entries). Every entry there
was returned by a literature tool; the `% verified-by:` line above each entry
names the call. Journal metadata is as returned by PubMed.

## How to read these notes

- **What a cited paper says** is taken only from the abstract (or, for three
  arXiv items, the text/report) that the tool returned. I did not read full
  texts of the journal articles. Any number quoted below is quoted from that
  abstract and attributed to it; it is not a result of this project.
- **"I found no paper that ..."** means: not found by the searches listed in
  the last section. It is a statement about those searches, not about the
  literature. A referee who knows a counter-example wins that argument.
- The "strongest objection" paragraphs are deliberately hostile.

## The novelty question, answered first

**Is "BRENDA rows mix mutants with wild-type" new? No.** The community that
trains predictors on BRENDA and SABIO-RK already treats this as known and
handles it by filtering or by modelling it:

- `Kroll2023TurNuP` describes its model as predicting turnover numbers "for
  natural reactions of wild-type enzymes", i.e. the training set was
  restricted on exactly this axis.
- `Li2021DLKcatPreprint` advertises that it "can capture kcat changes for
  mutated enzymes", i.e. variant rows were kept on purpose.
- `Qiu2026SAEKP` states it was "trained on wild-type and mutant enzyme data
  from BRENDA and SABIO-RK".
- `Kroll2024DLKcatCritique` and `Rousset2026Biases` are entirely about what
  goes wrong when variant rows are pooled: the second reports that variants of
  one enzyme occupy a narrow activity range and that simple baselines
  exploiting this match or exceed published models.
- On assay conditions: `vanEunen2010InVivoLike` and
  `GarciaContreras2012InVivo` showed years ago that the same enzyme gives
  different values under enzyme-specific versus standardized media;
  `Halling2018Missing` found critical metadata missing in every one of 11
  papers examined and confirmed common omissions in 100 papers used by
  SABIO-RK; `Wittig2014Challenges` is a curator's account of incompletely and
  imprecisely written source papers.

So the paper cannot present heterogeneity of database rows as a discovery.
What the listed searches did **not** turn up is a study that (a) takes an
automated retrieval path as the unit of analysis, (b) classifies its wrong
answers by attribution type (variant / compound / organism / condition),
(c) reports a rate, and (d) reports what an abstaining gate costs in coverage.
That measured error-to-refusal trade is the defensible contribution. The claim
should be worded as a measurement of a known hazard in a specific pipeline,
not as the identification of the hazard.

## Topic by topic

### 1. BRENDA

**Exists.** The database-issue series: `Jeske2019BRENDA`, `Chang2021BRENDA`,
`Hauenstein2026BRENDA`. The 2026 abstract reports about 5.8 million data
points on 112 288 enzymes from 15 335 organisms and 173 164 references, a
SPARQL endpoint, and a gene-centric search. `Heinen2010KID` is the same
group's text-mined (not curated) kinetic database, with manually verified
precision between 55% and 96% depending on category per its abstract.

**Difference.** These papers describe the resource. The claim is about what a
program does with a row once it has been fetched without the row's commentary
field being interpreted.

**Strongest objection.** "This is user error, not a database defect. BRENDA
records the variant, organism and conditions in the entry; a client that
discards them and then complains is measuring its own negligence. And you
could not even query the live service (the host is blocked in your
environment), so which release, which access path, and which fields did you
actually evaluate?" The paper needs to state the exact data snapshot and
access route, and to show that the fields needed for correct attribution are
free text rather than structured wherever that is the case.

### 2. SABIO-RK

**Exists.** `Wittig2012SABIORK`, `Wittig2018SABIORK`, `Rey2026SABIORK`
(76 973 entries from 8149 publications as of September 2026 per abstract;
JSON framework with version control; output in SBML or EnzymeML),
`Dudas2023SABIOvis`, `Wittig2014Challenges`, and `Funahashi2007CellDesignerSABIO`
as an early example of a modelling tool importing SABIO-RK query results
directly.

**Difference.** SABIO-RK already stores experimental conditions and exports
them. The claim concerns clients that resolve "a Km for enzyme X" to one
number.

**Strongest objection.** "SABIO-RK was designed around exactly the provenance
you say is lost. If your errors come mostly from one source, the finding is
'one database's export is harder to use', which is a much smaller paper.
Report the error taxonomy per source." Also: `Rey2026SABIORK` says the
resource is now used to train predictors and AI extractors, so the curators
consider machine consumption a first-class use and may already ship the
safeguards the paper proposes.

### 3. STRENDA guidelines and STRENDA DB

**Exists.** `Apweiler2005Uniformity` (the founding letter),
`Kettner2007GoodPractice`, `Gardossi2010Guidelines`, `Swainston2018STRENDADB`
(validation at submission time), `Halling2018Missing`, `Goldberg2023Equilibrium`.

**Difference.** STRENDA fixes the problem at the source, for future papers.
The resolver handles the legacy record as it is, at read time.

**Strongest objection.** "Your gate enforces a subset of the STRENDA checklist
after the fact. `Halling2018Missing` already says a computer system should
trap these omissions and that STRENDA DB traps many of them. What does your
gate check that STRENDA DB's validator does not, and why is refusing better
than their approach of requiring the field?"

*Gap:* the primary STRENDA Guidelines document itself was not found as a
PubMed record by my searches; the entries above are the closest verified
sources.

### 4. EnzymeML

**Exists.** `Range2022EnzymeML`, `Lauterbach2023EnzymeML`: an SBML-based
exchange format implementing the STRENDA Guidelines, carrying conditions,
time courses, model and estimated constants.

**Difference.** EnzymeML is a container. It guarantees that provenance can
travel, not that a consumer refuses when it is absent.

**Strongest objection.** "If the resolver emitted and consumed EnzymeML the
'gate' reduces to schema validation with required fields. Is the contribution
more than a validator?" `Pleiss2024Modeling` argues the whole field should be
FAIR-ified; a referee from that group will read the paper as a special case.

### 5. SBML, Antimony, libRoadRunner, Tellurium

**Exists.** `Hucka2003SBML`, `Keating2020SBML3`; `Smith2009Antimony`,
`Ma2023VSCodeAntimony`; `Somogyi2015libRoadRunner`, `Welsh2023libRoadRunner2`;
`Choi2018Tellurium`, `Medley2018TelluriumNotebooks`.

**Difference.** These are infrastructure the system uses. They make a model
reproducible given its parameters; they say nothing about whether a parameter
value belongs to the enzyme it is attached to.

**Strongest objection.** "SBML already has annotation mechanisms and BioModels
enforces MIRIAM annotation (see `MalikSheriff2020BioModels`). Provenance of a
parameter can be encoded today. You have built policy, not capability." Fair;
the paper should cite these as tools and claim nothing about them.

### 6. Gillespie stochastic simulation

**Exists.** `Gillespie2007Review` reviews the exact SSA and tau-leaping.

**Difference.** None claimed; cited as method.

**Strongest objection.** "Irrelevant to the claim; why is it in the paper?"
Keep to one sentence.

*Gap:* the original 1976/1977 algorithm papers could not be verified (see
below). Only the 2007 review is in the bibliography.

### 7. BioModels and reproducibility of published models

**Exists.** `LeNovere2006BioModels`, `MalikSheriff2020BioModels`,
`Tiwari2021Reproducibility` (assessment of model reproducibility and a
scorecard), `Porubsky2020BestPractices`.

**Difference.** That literature asks whether a published model reproduces its
own figures. The claim is one step upstream: whether the numbers fed into a
model were the right numbers. A model can be perfectly reproducible and
parameterized with a variant's constant.

**Strongest objection.** "BioModels curators already check models against the
reference publication. Your error class is caught whenever a human curates.
You are describing a failure of uncurated automation that nobody serious
relies on." The paper must therefore show that such automation is in fact
relied on (see topics 9 and 10).

### 8. Quality, heterogeneity and in vitro versus in vivo

**Exists.** `BarEven2011Moderately` (global analysis of several thousand
literature kcat and KM values), `Davidi2016InVivo` (in vivo maximal rates
versus in vitro kcat in *E. coli*; r2 = 0.62 in log scale per abstract),
`Heckmann2020Kinetic` (in vivo estimates predict proteomics better than in
vitro values), `Teusink2000Glycolysis` (half the glycolytic enzymes matched
in vivo flux within a factor of two), `vanEunen2010InVivoLike`,
`GarciaContreras2012InVivo`, `Krishnan2025SKiD` (a dataset whose abstract
says erroneous data met during integration were resolved manually, with pH
and temperature preserved), `Pleiss2024Modeling`.

**Difference.** These establish that even a correctly attributed in vitro
constant is noisy and condition-dependent. The claim is about a distinct,
discrete failure: the value is for a different protein, compound, organism or
condition than the one asked for.

**Strongest objection.** "Given a multi-fold disagreement between in vitro and
in vivo values and the scatter between laboratories, does mis-attribution
change any downstream conclusion? Show the effect size of a mis-attributed
constant against the spread of correctly attributed ones for the same enzyme.
If it sits inside the noise, your refusals cost coverage and buy nothing."
This is the most dangerous objection in these notes. `Rousset2026Biases`
sharpens it: variants of one enzyme occupy a narrow activity range, which
suggests many variant-as-wild-type errors are numerically small.

### 9. Machine-learning predictors trained on BRENDA and SABIO-RK

**Exists.** `Heckmann2018ML`, `Kroll2021KM`, `Li2021DLKcatPreprint`,
`Kroll2023TurNuP`, `Yu2023UniKP` (includes a pH- and temperature-aware
variant), `Boorla2025CatPred` (uncertainty estimates; benchmark sets of about
23k, 41k and 12k points for kcat, Km, Ki), `Qiu2026SAEKP`. Critiques:
`Kroll2024DLKcatCritique` (below 60% sequence identity to training data,
predictions worse than a constant; no mutant variation captured),
`Wang2025CataPro` (builds "unbiased datasets" to measure real performance),
`Rousset2026Biases`, `RimonMartinez2026Beyond` (all tested predictors at
R2 of 0.20 or lower on an LLM-extracted benchmark; benchmark rank does not
predict downstream model quality).

**Difference.** That critique literature is about leakage and generalization
of learned models. The claim is about retrieval of measured values, with no
learning involved.

**Strongest objection.** "This community cleans these labels routinely and
has published the cleaning. Your taxonomy is their preprocessing script.
Compare against their filters as a baseline: what does your gate refuse that
a standard wild-type-only, exact-substrate, organism-matched filter keeps?"
Second objection: `Boorla2025CatPred` already attaches a per-query uncertainty
whose low values correlate with accuracy, which is a soft form of selective
prediction in the same domain; the paper must say why a hard provenance gate
is preferable to a calibrated score.

### 10. Automated model construction and parameter balancing

**Exists.** `Smallbone2010GenomeScale` (parameters pulled from a kinetic model
repository), `Stanford2013Systematic` (layered workflow; abstract concedes
"crudely selected data"), `Lubitz2010ParameterBalancing` and
`Lubitz2019ParameterBalancing` (Bayesian completion of incomplete,
inconsistent constants, accounting for pH and temperature),
`Sanchez2017GECKO` and `Domenzain2022GECKO2` (automated, version-controlled
enzyme-constrained models), `Spasic2009KiPar`.

**Difference.** These are the consumers. Their stated policy is the opposite
of abstention: fill every gap with the most plausible value so the model is
complete.

**Strongest objection.** "Abstention is useless to us. A genome-scale model
with holes does not run. Parameter balancing exists precisely because refusing
is not an option; it treats a doubtful value as an uncertain observation
instead of deleting it. Show that a gated-then-balanced pipeline beats a
balanced-only pipeline on some downstream prediction, or concede the gate is
only useful for small teaching models." The paper should scope its claim to
settings where a wrong number is worse than no number, and say so.

### 11. Text mining and LLM-based extraction of kinetic parameters

**Exists.** Pre-LLM: `Heinen2010KID`, `Spasic2009KiPar`. LLM era:
`Wei2025EnzyExtract` (137 892 full texts processed; 218 095 entries; 89 544
kinetic entries absent from BRENDA, all per abstract), `Zhou2025zERExtractor`
(schema includes a mutations field, source organism and pH; human-in-the-loop
correction), `Guo2026BioPromptX` (26 493 new kinetic parameters for two
organisms).

**Difference.** These systems enlarge the pool of numbers and validate by
agreement with BRENDA. The claim is that agreement with BRENDA on the value
does not establish correct attribution of the value.

**Strongest objection.** "Extractors now capture variant, organism and
conditions as structured fields; `Zhou2025zERExtractor` lists them in its
schema. Your problem is being engineered away at ingestion. A read-time gate
on legacy exports is a stopgap with a short shelf life." Counter-evidence to
have ready: `RimonMartinez2026Beyond` reports sharply lower predictor accuracy
on the LLM-extracted set than on the BRENDA-derived set, which is at least
compatible with noisier attribution in extracted data. It does not prove it.

*Unverified lead:* the reference list of `Zhou2025zERExtractor` cites an
"Enzyme Co-Scientist" bioRxiv preprint (2025) on LLM kinetic-data extraction.
My PubMed title search for it returned nothing, so it is not in the
bibliography.

### 12. LLM citation fabrication

**Exists.** `Walters2023Fabrication` (55% and 18% fabricated citations for two
chatbot versions, per abstract), `Bhattacharyya2023Fabricated` (47% fabricated,
46% authentic but inaccurate, 7% authentic and accurate among 115 references),
`Chelli2024Hallucination`, `Zhao2026HallucinationsWild` (non-existent
citations in four corpora rising after late 2022).

**Difference.** That literature measures references that do not exist. The
claim covers the harder case: the reference exists, the number is in it, and
it describes something else.

**Strongest objection.** "Then your problem has nothing to do with language
models; a SQL join produces it. Why frame it alongside hallucination at all?"
Reasonable. Use these citations only to motivate why a system must carry a
verifiable source for every constant, and note that
`Zhao2026HallucinationsWild` itself calls real-but-unsupportive citations the
harder, unmeasured problem.

### 13. Selective prediction and abstention

**Exists.** `Geifman2017Selective` (risk-coverage framework; a selection
function with a guaranteed risk bound at a stated confidence),
`Wen2024Abstention` (survey; lists coverage, abstention accuracy and
risk-coverage area among metrics; names over-abstention as a recurring
failure).

**Difference.** The gate here is rule-based on provenance fields, not a
learned confidence threshold.

**Strongest objection.** "Then report it properly: a risk-coverage curve, not
one operating point, and a comparison with a confidence-threshold baseline.
`Geifman2017Selective` gives a risk guarantee with a stated probability; you
give none. And your 'errors converted to refusals' needs the denominator: how
many correct answers were also refused? Without that, 'refuse everything' is
optimal under your metric." The paper must report coverage, selective risk,
and the false-refusal rate together.

*Gap:* the older reject-option literature that `Geifman2017Selective` builds
on was not verified through any tool and is absent from the bibliography.

### 14. FAIR, M-CSA, PDB

**Exists.** `Wilkinson2016FAIR`; `Ribeiro2018MCSA` (961 entries, 423 with
detailed mechanisms per abstract); `Berman2000PDB`.

**Difference.** Resources and principles the system relies on.

**Strongest objection (FAIR).** "FAIR's emphasis is machine-actionability.
Your result reads as: these databases are FAIR enough to fetch from and not
FAIR enough to fetch from safely. Say that, and say which sub-principle fails,
instead of introducing a new term." **(M-CSA / PDB)** "A PDB entry is very
often a variant or a different organism's ortholog. If you gate kinetic
constants on variant identity but attach structures without the same gate,
the system is inconsistent." Worth checking in the code before submission.

## What could not be verified

| Item sought | Outcome |
|---|---|
| Gillespie's original exact-SSA papers (1976, 1977) | PubMed `lookup_article_by_citation` returned `pmid: null` for both. Not in bibliography; only the 2007 review is. |
| Journal version of the DLKcat paper | PubMed title search returned 0 and citation lookup returned null. bioRxiv returned the preprint with the journal DOI. Volume and pages appear only in another paper's reference list, so they are recorded in the entry's note, not in fields. |
| Primary STRENDA Guidelines document | Not surfaced by the PubMed queries run. |
| Classical reject-option / selective-classification papers before 2017 | Not searched in a database that indexes them; none included. |
| Any item via the Consensus search tool | All three calls failed (two rate-limit errors, then a usage-quota error). Zero entries rest on Consensus. |
| A study quantifying attribution errors of automated retrieval from BRENDA or SABIO-RK | Not found. The PubMed query combining BRENDA with mutant/wild-type and kcat terms returned one record (`Qiu2026SAEKP`); two further queries on data quality, label noise and leakage returned zero. Absence here is weak evidence only. |
| "Enzyme Co-Scientist" preprint | PubMed title search returned nothing relevant. Not included. |

## Notes for whoever edits the bibliography

- Four entries have author lists truncated with `and others`; each says so on
  its `verified-by` line.
- `Rey2026SABIORK` has no volume or pages because PubMed returned none
  (electronic publication 2026-11-05).
- Two entries have no DOI because PubMed returned none
  (`Funahashi2007CellDesignerSABIO`, `Kettner2007GoodPractice`).
- Three article-number "pages" values were taken from the DOI suffix because
  PubMed returned no page field; each is flagged.
- Three published titles in the citation-fabrication group contain the names
  of commercial chatbots. They are reproduced verbatim because they are the
  titles. If house rules forbid such names anywhere in project files, drop
  those three entries and keep `Zhao2026HallucinationsWild`.
- `Wilkinson2016FAIR` has a published correction (noted on its
  `verified-by` line).
- Six entries are preprints (`@misc`). `RimonMartinez2026Beyond` and
  `Li2021DLKcatPreprint` have journal versions whose DOIs are in their notes.

## Searches run

PubMed `search_articles` (title/author-restricted queries) for: BRENDA in
Nucleic Acids Research; SABIO-RK; STRENDA; EnzymeML; libRoadRunner; Tellurium;
Antimony; SBML (2003 and Level 3); BioModels; reproducibility of systems
biology models; the moderately efficient enzyme; in vivo catalytic rates;
named predictors (DLKcat, TurNuP, UniKP, CatPred, CataPro); machine learning
on turnover numbers; parameter balancing; LLM extraction of kinetic
parameters; GECKO; fabricated or hallucinated references; text mining of
kinetic parameters; in vivo-like kinetics; systematic construction of kinetic
models; FAIR principles; M-CSA; Protein Data Bank; stochastic simulation of
chemical kinetics; BRENDA with mutant/wild-type terms; kinetic-parameter data
quality, label noise and leakage. PubMed `get_article_metadata` for the 63
records used (plus a handful fetched and discarded as off-topic). PubMed
`lookup_article_by_citation` for three citations (all null). alphaXiv
`discover_papers` three times (abstention; kinetic extraction and leakage;
hallucinated citations), `lookup_paper` three times, `get_paper_content` four
times. bioRxiv `get_preprint` twice. Consensus `search` three times (all
failed).

## Added in revision (2026-12-26)

- `Bekiaris2020AutoPACMEN` (PMID 31937255), metadata and abstract from PubMed:
  automatic read-out and processing of enzymatic data from different databases.
- `Domenzain2022GECKO2`: full text read (PMC9246944). Its automated retrieval
  takes the BRENDA entries for non-mutant enzymes and, where an organism has
  none, those of the phylogenetically closest organism. So dropping mutant
  entries is existing practice and the manuscript says so.
- `Davidi2016InVivo`: the abstract says that in vitro and in vivo values
  generally concur (r2 = 0.62 on a log scale, root mean square difference
  3.5-fold). It is cited in those words, not as evidence of disagreement.
- No longer cited for claims their abstracts do not make: BarEven2011,
  Smallbone2010, Stanford2013.
- A PubMed search for papers on parsing BRENDA found no parser paper. No
  journal version of `Li2021DLKcatPreprint` was found in PubMed.
