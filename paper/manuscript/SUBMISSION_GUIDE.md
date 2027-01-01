# Submitting this paper to Computational Biology and Chemistry

Written 2026-12-29, revised 2026-12-31 after a fifth referee pass and retargeted
at a named journal. It is a checklist, not an endorsement: the first section is
what still has to happen before a submission is honest, and nothing below should
be read as saying the paper is ready. By its own protocol it is not, and the
manuscript says so.

Any estimate of this paper's chances that you may have read alongside this guide
is somebody's judgement, not a journal statistic, and is not repeated here.

Everything here is checkable from the repository. Where a step needs a person
rather than a command, it says so and says who.

---

## 1. What must be done first, in order

These are blocking. Four independent referee passes put the first one first
every time, and so does the paper's own protocol
(`paper/heldout/PROTOCOL.md`, Labels).

### 1.1 Expert adjudication of the labels — blocking

Every rate in the paper is a rate of **declared** attribution error.
An AI annotator read each row's BRENDA commentary and judged whether it
describes the natural, untagged enzyme in an ordinary assay. No biochemist has
checked a single label against the paper the row came from. Until one has, the
paper cannot say how often a lookup returns a biologically wrong constant; it
can only say how often it returns a row that this labelling scheme calls wrong.

The work is already scoped for you:

| What | Where | Size |
|---|---|---|
| **The packet, for all three samples** | `paper/adjudication/` (start at its `README.md`) | 1,077 rows |
| — the rows that decide a score | `packet/<sample>/worksheet.tsv`, tier 1 | 627 |
| — rows every annotator called **usable**, the controls | tier 2 | 300 |
| — an audit of annotator A, drawn by the seed alone | tier 3 | 150 |
| The labelling guide the adjudicator should start from | `paper/heldout/labels/GUIDE.md` | — |
| The earlier, sample-only lists this supersedes | `paper/heldout3/for_adjudication.md`, `paper/results/heldout_for_adjudication.md` | 149, 60 |

The packet is blinded: the worksheet carries the row, the query, the commentary
and the paper, and no label, no arm and no tier. `key.tsv` beside it holds those
three, for afterwards. Each row gives its citation and, for about nine in ten, a
PubMed link, read from the stored page's own References table
(`paper/adjudication/references.py`); for 189 rows BRENDA served no References
table and the row says so rather than guessing. `score_adjudicated.py` reads a
filled worksheet back and reports agreement with each annotator (with Cohen's
kappa on the error verdict), what the human labels do to each arm on the
adjudicated rows, and the undeclared-error bound the controls earn.

Two things the list does not yet cover, and both matter:

1. **Rows labelled usable.** Checking only the rows an arm got wrong measures
   the annotator's false positives and nothing else. Draw a stratified random
   sample of rows labelled `usable` — oversampling the 89 first-sample answers
   whose commentary is empty — and check those too. Without it the undeclared
   error rate, which is the rate that actually harms a user, stays unmeasured,
   and the paper says so in Limitations.
2. **Annotator A.** After sample 2 was scored, a review of the twenty rows the
   two annotators disagreed on found nine labels of annotator B that
   contradicted the row's own words. Annotator A carries every primary result
   and was checked on exactly those nine rows. Tier 3 of the packet draws 150
   rows for that audit.

Both gaps are now scoped rather than merely named, which is the only part of
this step that could be done without a biochemist. The reading itself cannot.

**Before the first row is read**, `paper/adjudication/REVISION_RULE.md` fixes what
the result is allowed to do to this paper: four bands on the disagreement rate of
the error verdict, what each band forces (from "the rates stand" through
"recompute and report both" to "withdraw the rates and publish the benchmark and
the disagreement"), and the procedural rules that bind regardless of band -- no
moving a threshold afterwards, no re-reading a row because its verdict was
inconvenient, no reporting tier 1 without tier 2. `score_adjudicated.py` prints
the band rather than leaving it to be chosen, and `Tests/test_adjudication_packet.py`
fails if the document's thresholds and the script's stop agreeing. A rule written
after the disagreement rate is known is not a rule, which is why it is already in.

Minimum defensible version: two people with enzymology training, blind to which
arm returned which row, each labelling the same stratified subset; disagreements
to a third; agreement reported per class with a chance-corrected statistic, not
as raw agreement. Report the result under both the strict and the
tag-as-usable conventions, because the third sample's primary result changes
sign between them.

### 1.2 Record what produced the labels — blocking, and down to one field

Everything about the labelling that the repository can establish is now
written down, computed from the files rather than typed, in
`paper/results/model_provenance.json` (built by
`paper/adjudication/make_provenance.py`) and summarised in Methods: each
sample's guide and the instruction text inside it with their SHA-256, the date
the instructions were given, the prompt's length, the task and row counts per
annotator run, what the annotator was shown and what it was withheld, and the
measured agreement between runs A and B on every field.

**One field is still empty and only the author can fill it.** No model
identifier, version or decoding setting was captured at labelling time, and
nothing in the repository can recover one. `annotator_model` is therefore a
placeholder. Replace it with what you actually ran, and update
`annotator_model_note` in the same edit.

Two tests hold the line until you do. `Tests/test_model_provenance.py`
fails if the field names a model while the note still says none was recorded,
and fails if this guide's checklist ticks item 1.2 while the placeholder
stands. So the item below cannot be ticked by anyone but you, and ticking it
without filling the field turns the suite red.

### 1.3 Archive a citable snapshot — done, with one residue stated

Done on 2027-01-01. The `paper-v1` release of `smyanator/caterva`, cut at
commit `df8b99a9`, is archived at Zenodo as a 40.4 MB record. Availability
cites the version DOI, `10.5281/zenodo.25858868`, rather than the concept DOI,
`10.5281/zenodo.25858867`, because the concept DOI resolves to whichever
version is newest and so does not fix what a reader sees. The concept DOI is in
`CITATION.cff` and the README badge instead, where "latest" is what is wanted.
Zenodo read its metadata from `.zenodo.json`; `Tests/test_zenodo_metadata.py`
holds that file to the same claims the manuscript makes.

**The residue.** Reproducing the results means checking out four historical
commits and copying directories between them (`paper/README.md`). The Zenodo
record is a snapshot of the working tree, not of the repository — the zip has
no `.git` — so those commits do **not** resolve inside the archive. A reader
who has only the Zenodo download can rerun the analyses from the committed
inputs, which are all present, but cannot replay the protocol history that
makes the pre-registration claims checkable; for that they need the GitHub
repository, which Availability also cites. Software Heritage, which the record
reports as pending archival, does preserve the history, so this residue is
likely to close on its own rather than needing a second deposit.

### 1.4 Read the related work — done, with its residue stated

Section 2 cites 24 works, not 27. All 24 were retrieved: 13 were read in full,
10 were reachable only as abstracts, and `Apweiler2005Uniformity` is a two-page
letter for which PubMed holds no abstract at all, so it is cited from its title
and authorship. Section 2 now says exactly that, and every figure it quotes
comes from a full text.

The reading changed the section. Three claims were wrong or unsupported and
are fixed: `Bekiaris2020AutoPACMEN` applies no provenance filter whatever (the
words *mutant* and *wild-type* do not occur in it) and `Krishnan2025SKiD`
deliberately **keeps** mutants, which are 74.7% of its unique enzymes, so
neither belonged in a list offered as evidence that dropping mutant rows is
established practice; of the four retrieval pipelines cited, only GECKO 2.0
drops them. The reading also supplied the hard counts the motivation lacked
(32.9% of BRENDA's `kcat` entries classed mutant by BRENDA itself, per
`Li2022DLKcat`) and the nearest precedent for the filter under test
(`Rousset2026Biases`, who build the same keyword filter and name both of its
failure modes).

**The novelty claim survives, and is now stated more narrowly.** Each agent
was asked adversarially whether its paper measures the misattribution rate
itself; five readings were sent for independent re-verification; none of the
24 measures it. Section 2's closing paragraph now credits each precedent by
name before saying what is left unmeasured.

What remains: the 10 abstract-only references. None of them is load-bearing —
no figure is quoted from any of them — but an editor may still ask, and the
honest answer is that the publisher's host was unreachable from the machine
this work was done on.

---

## 2. Where to send it: Computational Biology and Chemistry

**Target: _Computational Biology and Chemistry_ (Elsevier, ISSN 1476-9271), as a
full-length article, by the subscription route at no charge.**

Everything in this section about the journal came from indexed copies of the
publisher's pages and from secondary records, not from the live site, which
returned a CAPTCHA when checked on 2026-12-31. Crawl dates are given. **Confirm
each starred item on the live Guide for Authors and on the submission screen
before uploading** — they are the ones that would cost you a resubmission.

| What | Value | Where it came from |
|---|---|---|
| Route and cost | Subscription, **$0** to the author\* | Publisher Insights, crawl 2026-05-04 |
| Acceptance rate | 8–9%, journal-wide, definition unpublished | Elsevier catalogue index, crawl 2026-11/12 |
| First decision | ~6 days | Publisher Insights, crawl 2026-05-04 |
| To acceptance | ~84 days publisher; 84–94 days accepted-only medians | Publisher + secondary, Dec 2026 |
| Impact factor | 3.4 (2025); CiteScore 5.2 (2025) | Elsevier catalogue, Scopus source page |
| Indexing | Scopus, MEDLINE, SCIE | Lists checked 2026-12-25 |
| Editors-in-Chief | Qin Ma (Ohio State), Donald Hamelberg (Georgia State) | OSU lab news 2025-06-19 |

A ~6-day median first decision means most rejections are desk rejections. The
editor's read is the gate, not the referees'.

### Why this journal, and why the framing had to change

CBAC publishes benchmarking and methods-evaluation work — a 2025 comparison of
eight optimisers in message-passing neural networks, with no new model, is the
closest precedent for a paper whose result is "the complicated thing bought
nothing". It also publishes enzyme-kinetics work built on BRENDA and SABIO-RK
(PreTKcat, 2025). What it has **not** recently published is a database-audit
paper, so the cover letter has to do the work of justifying the genre.

Its scope statement warns that "premature modeling exercises without additional
biological insights will not be considered". That sentence is the nearest thing
in the journal's own words to this paper's main risk, and it is why the
annotation limitation has to be visible rather than buried.

### The three things an editor can desk-reject this on

1. **No human gold standard for the labels.** Section 1.1 above. This is the
   one a careful editor will see from the abstract alone.
2. **Reading as a software evaluation.** Fixed: the title, abstract and
   highlights now lead with the error mechanics and name no product. The
   resolver appears as one of four policies compared, which is what it is.
3. **No demonstrated downstream consequence.** The paper measures what a
   returned row *describes*, not what a wrong row does to a model. Section 7's
   value-spread result (taking the median survivor raises the constant about
   threefold) is the closest thing to it and should be pointed at in the cover
   letter, but it is not a flux analysis and should not be called one.

A fourth, lower risk: novelty against the misannotation literature. The paper
positions itself against that work in Section 2; keep that positioning, because
without it this reads as rediscovering Schnoes et al.

---

## 3. The abstract and the highlights

The manuscript's abstract is now **250 words**, unstructured, which is the limit
the secondary records give for this journal.\* It leads with the error mechanics
and carries the lower-bound finding. No separate cut-down version is needed.

If a venue allows a longer abstract, the fuller version — which also carries the
convention reversal and the point mass at zero — is recoverable from the Results
section; do not re-expand it for CBAC.

**Highlights** are in `paper/manuscript/HIGHLIGHTS.txt`, five lines, each within
Elsevier's 85-character limit, verified by `Tests/test_highlights.py`, which also
fails if a highlight starts claiming an advantage the data do not support:

```
Naive BRENDA lookup misattributes 11-15% of enzyme-kinetics records
Attribution error exceeds 33% when a query returns several candidate rows
A four-word commentary filter matches a 14-rule engine (4.3% vs 4.6%)
Adding tag and fusion words to that filter cuts the error to 1.1-2.0%
25.6% of apparently clean rows concealed a mutation or tag (SABIO-RK)
```

**Graphical abstract:** encouraged, and Elsevier's 2026 policy forbids making one
with general-purpose generative AI. This repository therefore does not contain
one, and will not generate one. Figure 3 (refusals and error classes) or the
query-to-decision flow is the natural basis if you want to draw one yourself.\*

---

## 4. Cover letter

Address it **"Dear Editors"**. Do not address either Editor-in-Chief by name as
though the paper had been assigned to them.

Write it for a bioinformatician rather than an enzymologist: lead with the
lookup error rates and what they mean for anyone filling a kinetic model, and
define BRENDA and SABIO-RK in a clause each.

> Dear Editors,
>
> I submit "Attribution error in automated enzyme-kinetics database lookups"
> for consideration as a full-length article.
>
> Programs that fill kinetic models automatically from BRENDA, the standard
> repository of enzyme kinetic constants, can return a constant that was
> measured on a mutant, a tagged construct or an altered preparation as though
> it described the unmodified enzyme. Across 1,973 answerable queries on 199
> enzymes, drawn in three samples by rules fixed before any page was fetched,
> an exact organism-and-compound lookup returned such a row in 11.3%, 14.6% and
> 13.15% of queries, and in over a third of the queries where several rows
> matched. The information needed to avoid most of them is sitting in the row's
> free-text commentary: a four-word keyword filter on that field cut the rate
> to 4.3%, and adding tag and fusion words took it to 1.1–2.0%.
>
> The paper's second result is a negative one, and I report it because it is the
> result. A rule-based resolver I wrote, with fourteen ranked rules, showed no
> advantage over the four-word filter in any of the three samples; on the second
> it was worse than the longer filter by an interval excluding zero. No sample
> was sized to show equivalence and no margin was fixed in advance, so the paper
> states the bound instead: the most favourable interval still caps any
> advantage at 2.25 percentage points. Complexity bought nothing detectable.
>
> One finding cuts against my own numbers and I would rather state it here than
> have a referee find it. The labels and the policies read the same commentary,
> so a modification the commentary never mentions is invisible to both. I
> therefore scored the labels against SABIO-RK, which curates the same primary
> literature by hand and records the enzyme's form as a field. On the 43 rows
> whose source paper both databases curated, the two curations disagree on 11,
> every disagreement one way: the commentary declares nothing while SABIO-RK
> records a tag or a mutation. Every rate in the paper is therefore a lower
> bound, and the title, abstract and Limitations say so. Because the omission is
> invisible to every policy equally, the comparison between them stands.
>
> Two limitations remain central, and the manuscript treats them that way.
> First, the labels are AI annotations and no biochemist has read them against
> the source papers; the rows that decide each score are listed in the
> repository for adjudication, with a revision rule fixed before any row was
> read that says what each possible outcome obliges me to do. Second, the
> outcome judges what a returned row describes, not whether its number is right:
> because BRENDA lists matching rows in ascending order, a filter returns the
> smallest surviving constant, a roughly threefold bias in the value that
> Section 7 quantifies. That is a value-selection analysis, not a flux analysis,
> and I do not claim otherwise.
>
> All data, code, protocols, labels, prompts and a full list of protocol
> deviations are in the repository cited in Availability, archived at the DOI
> given there. Every number printed in the paper is checked against its source
> file by a script included with it. AI use in both the research and the writing
> is declared in the manuscript, and the annotators are described reproducibly
> in Methods. There is no funding to declare, the work is not under
> consideration elsewhere, and I have selected the subscription route.
>
> Yours faithfully,

---

## 5. Pre-submission checklist

Commands assume the repository root and `.venv/bin` first on `PATH`.

```bash
python paper/manuscript/make_numbers.py --check
```

```bash
cd paper/manuscript && latexmk -pdf main.tex && grep -c Overfull main.log
```

```bash
make guards
```

**Blocking, and nobody else can do them:**

- [ ] 1.1 expert adjudication of the labels, and the Limitations bullet
      rewritten to match. Partly answered: the SABIO-RK curation bounds the
      undeclared part, but it checks only the enzyme's form, never whether the
      number is right.
- [ ] 1.2 `annotator_model` filled in — only the author knows it
- [x] 1.3 Zenodo DOI minted and cited in Availability
- [ ] ORCID registered and added to the title block

**Done, each verified by a command rather than by memory:**

- [x] 1.1b undeclared part bounded against an independent curation
      (`paper/results/ground_truth_sabiork.json`, Section 5.4)
- [x] 1.2a annotator provenance recorded bar the model identifier
- [x] 1.4 related work retrieved and Section 2 rewritten (13 of 24 in full)
- [x] abstract 250 words, unstructured, leads with the error mechanics
- [x] keywords, 7 of them, after the abstract
- [x] highlights, 5 lines, each ≤85 characters (`Tests/test_highlights.py`)
- [x] title names no product and leads with the finding (206 characters)
- [x] AI declared twice: reproducibly in Methods, and in Elsevier's
      named declaration immediately before References
- [x] no figure generated by AI; all drawn from data by named scripts
- [x] numbered sections; author–date references, alphabetical (`plainnat`)
- [x] 28 references, under the 50 some secondary records give as the limit
- [x] `make_numbers.py` reports 0 not-found entries (245 figures, 29 by eye)
- [x] `main.log` reports 0 Overfull boxes
- [x] every % in the text carries its n/N
- [x] cover letter leads with the finding that cuts against the paper

**At the submission screen, because the index could not settle them:**

- [ ] article type list — submit as a full-length article, not a short
      communication, unless the live guide offers one
- [ ] highlights and graphical-abstract requirement as the live guide states it
- [ ] reference limit (secondary records conflict: 50, or none)
- [ ] anonymised or single-anonymised review — matters if you post a preprint
- [ ] **select Subscription, never Open Access, at every prompt; confirm $0 on
      screen and screenshot it**
- [ ] colour figures: choose colour online only, if asked

**If time allows:**

- [ ] 4–6 suggested reviewers with institutional emails verified from their own
      pages, drawn from BRENDA/SABIO-RK curation, kinetics-ML datasets
      (SKiD, DLKcat, CatPred) and biocuration; exclude anyone who reviewed this
- [ ] preprint on bioRxiv, disclosed in the cover letter with its DOI
- [ ] a downstream sensitivity analysis — swap naive versus filtered parameters
      in two or three published models and report the spread. This is the one
      addition that would need new computation, and it is why item 3 in the
      desk-risk list stays open

---

## 6. What to expect

Most rejections at this journal are desk rejections, so the abstract and the
first page carry almost all of the risk. A fair referee will ask for
adjudication and will be right to; expect the first round to be about the
ground truth rather than the statistics, which five passes have now worked over.

The statistics most likely to draw a comment are the enzyme-cluster bootstrap's
point mass at zero (Section 5.7, with the arithmetic) and the absence of a
pre-specified equivalence margin. The paper acknowledges both and now states
the bound the intervals do support instead of leaning on a non-significant
test, which is the correct repair and should be said plainly if asked.

### If CBAC rejects it

All of these are Elsevier subscription titles with a $0 route; the APCs are
listed only so you can recognise and refuse them.

| Journal | What it would need | OA APC, for reference |
|---|---|---|
| Journal of Biomedical Informatics | Reframe as informatics methodology; harder, clinical centre of gravity | ~$3,550 |
| Computer Methods and Programs in Biomedicine | Biomedical framing; slower | ~$3,320 |
| BioSystems | Must link to biological organisation, not purely computational | ~$3,010 |
| Journal of Theoretical Biology / Mathematical Biosciences | A stronger theoretical treatment of attribution error | ~$2,580 / ~$2,590 |

Avoid *Methods*: its scope wants an experimental component. On rejection
Elsevier may offer a transfer — check each suggested target is hybrid before
accepting, since some are fully open access with a mandatory APC.
