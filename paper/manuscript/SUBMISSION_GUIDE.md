# Submitting this paper

Written 2026-12-29, after the fourth referee pass. It is a checklist, not an
endorsement: the first section is what still has to happen before a submission
is honest, and nothing below should be read as saying the paper is ready. By
its own protocol it is not, and the manuscript says so.

Everything here is checkable from the repository. Where a step needs a person
rather than a command, it says so and says who.

---

## 1. What must be done first, in order

These are blocking. Four independent referee passes put the first one first
every time, and so does the paper's own protocol
(`paper/heldout/PROTOCOL.md`, Labels).

### 1.1 Expert adjudication of the labels — blocking

Every rate in the paper is a rate of **commentary-labelled** attribution error.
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

### 1.3 Archive a citable snapshot — blocking for most journals

Reproducing the results currently means checking out four historical commits
and copying directories between them (`paper/README.md`). Deposit a release on
Zenodo, get the DOI, and cite it in Availability. Tag the release so the
commits in `paper/README.md` resolve inside it.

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

## 2. Where to send it

The paper is a negative, methodological result about retrieval from a
biological database, with an unusual amount of protocol and deviation
reporting. That shape fits some venues much better than others.

| Venue | Fit | What it needs from you |
|---|---|---|
| **Bioinformatics** (OUP), Applications Note or Original Paper | Good: a tool plus a benchmark, methods-first readership | Abstract to 250 words; the software must be installable and documented (it is); Original Paper if the benchmark leads, Applications Note if the tool does |
| **BMC Bioinformatics** | Good: no novelty requirement, tolerant of negative results and long methods | Structured abstract; the length here is not a problem |
| **PLOS ONE** | Good: explicitly publishes negative and null results, judges soundness not importance | Data availability statement pointing at the Zenodo DOI |
| **Database** (OUP) | Strong on topic: it exists for biological database quality | Frame as a database-quality audit; they will want adjudication done |
| **GigaScience** / **Scientific Data** | Good if the benchmark is the contribution | Needs the labels released as a documented dataset with a schema |
| **Nucleic Acids Research** | Poor: the Database issue is for resources, not audits of them | — |
| **Nature Catalysis / Nature Methods** | Poor: not a methodological advance of that size, and the result is null | — |
| **bioRxiv** first | Recommended regardless | Nothing; do this once 1.1–1.3 are done |

Recommendation: **bioRxiv immediately after adjudication, then Bioinformatics
as an Original Paper, with BMC Bioinformatics as the fallback.** Do not try a
Nature-family journal; the paper's value is its honesty and its benchmark, and
neither is what those venues select for.

A note on authorship you should settle before submitting: a single-author
manuscript whose software, analysis code, draft and labels were all produced by
an AI assistant under your direction will draw questions, and the `Use of AI
tools` section invites them openly. That is the right call. Be ready to say, in
a cover letter, exactly which numbers a human verified by hand and how. Right
now the honest answer is: the protocol decisions, the sampling rules and the
reading of the primary outcome; not the labels.

---

## 3. Journal-ready abstract, 356 words

The manuscript's own abstract runs long on purpose (593 words) — it carries the
estimand caveat, the convention reversal and the lower-bound finding, which
referees asked to see there. Where a journal caps it, use this, which fits the
350-word structured limit most of the target venues set:

For a 250-word cap, cut in this order, which drops no number the paper's claims
rest on: the bootstrap interval, then the ascending-row-order sentence, then the
clause naming what SABIO-RK is. Do not cut the sentence saying every rate is a
lower bound; that is the one a referee will otherwise find for you.

> **Background.** Programs that fill kinetic models from BRENDA can return a
> constant measured on a mutant, a tagged construct or an altered preparation
> as if it described the unmodified enzyme. How often a lookup returns such a
> row is not well documented, and how often the commentary fails to say so is
> less documented still.
>
> **Methods.** Three samples of enzymes, each drawn by a rule fixed before any
> page was fetched (382 answerable queries on 39 enzymes, then 800 and 791 on
> 80 each, the last two registered in advance), were put to an exact
> organism-and-compound filter, to keyword filters on the row commentary, and
> to a rule-based resolver that reads the commentary and either returns a row
> or refuses. The outcome is whether a returned row was labelled as describing
> other than the natural, untagged enzyme in an ordinary assay. AI
> annotators made those labels from the same commentary the filters read, and
> no expert has checked them against the source papers; to bound what the
> commentary does not declare, they were also scored against SABIO-RK, which
> curates the same literature by hand and records the enzyme's form as a field.
>
> **Results.** The exact filter returned such a row in 43 of 382 first-sample
> answers (11.3%; enzyme-cluster bootstrap 95% interval 6.9–16.3). A
> four-word commentary filter
> left 16 of 376 (4.3%), against the resolver's 17 of 368 (4.6%). The resolver
> showed no advantage over that filter in any of the three samples, and on the
> second it was wrong more often than a longer one. Because BRENDA lists
> matching rows in ascending order, a filter returns the smallest surviving
> value. On the 43 rows whose source paper SABIO-RK also curated, the two hand
> curations disagree on 11, every disagreement one way: the commentary declares
> nothing while SABIO-RK records a tag or a mutation.
>
> **Conclusions.** Reading the commentary accounts for the whole measured gain,
> but every rate is a lower bound: the commentary has a floor beneath it that
> careful reading does not reach. Because that omission is invisible to every
> policy equally, the comparison between them stands. Adjudication against the
> source papers is the next step.

---

## 4. Cover letter, with the weaknesses stated

Do not hide the three things a referee will find anyway. Say them first.

> Dear Editor,
>
> I submit "Declared attribution errors in BRENDA lookups of enzyme kinetic
> constants" for consideration as an Original Paper.
>
> The paper reports a base rate and a negative result. An exact
> organism-and-compound lookup of BRENDA returned a row describing a mutant, a
> tagged construct or an altered preparation in about one answer in nine, and in
> about a third of queries where several rows matched, reproduced across three
> independent samples of enzymes. Filtering the row commentary on four words
> removes most of those rows. A rule-based resolver I wrote, with fourteen
> ranked rules, showed no measurable advantage over that filter in any of the
> three samples, and in one sample it was worse. I report that result because
> it is the result.
>
> One finding cuts against my own numbers and I would rather state it here than
> have a referee find it. The labels and the policies read the same commentary,
> so a modification the commentary never mentions is invisible to both. To
> bound that, I scored the labels against SABIO-RK, which curates the same
> primary literature by hand and records the form of the enzyme as a field. On
> the 43 rows whose source paper both databases curated, the two curations
> disagree on 11, and every disagreement runs one way: the commentary declares
> nothing while SABIO-RK records a tag or a mutation. Every rate in the paper
> is therefore a lower bound, and the title, abstract and Limitations say so.
> The omission is invisible to every policy equally, so the comparison between
> them stands; if anything it strengthens the case for refusing on a bare
> commentary.
>
> Two further limitations are central rather than peripheral, and the
> manuscript treats them that way. First, the labels are AI-made and no
> biochemist has read them against the source papers; the rows that decide each
> score are listed in the repository for adjudication, together with a revision
> rule fixed before any row was read that says what each possible outcome
> obliges me to do. Second, the outcome judges what a returned row describes,
> not whether its number is right: because BRENDA lists matching rows in
> ascending order a filter returns the smallest surviving constant, which is a
> threefold bias in the value. An earlier draft of Section 7 also claimed the
> filters' good attribution score rested partly on that row order; a
> permutation control I then ran shows that was wrong on magnitude, and the
> section now reports the correction.
>
> All data, code, protocols, labels and a full list of protocol deviations are
> in the repository cited in Availability. Every number printed in the paper is
> checked against its source file by a script included there.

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

- [x] 1.1a the revision rule fixed in advance (`paper/adjudication/REVISION_RULE.md`)
- [ ] 1.1 expert adjudication done (`paper/adjudication/`), and the Limitations
      bullet rewritten to match. Partly answered already: an independent hand
      curation (SABIO-RK) now bounds the undeclared part on 43 rows, which is
      what Section 5.4 reports. It does not replace a biochemist reading the
      source papers, because it checks only the enzyme's form, not whether the
      number is right.
- [x] 1.1b the undeclared part bounded against an independent curation
      (`paper/results/ground_truth_sabiork.json`, Section 5.4)
- [x] 1.2a annotator provenance recorded, bar the model identifier
      (`paper/results/model_provenance.json`)
- [ ] 1.2 `annotator_model` filled in by the author --- only they know it
- [ ] 1.3 Zenodo DOI minted and cited in Availability
- [x] 1.4 related work retrieved and Section 2 rewritten (13 of 24 in full; the
      residue stated in the section itself)
- [x] abstract cut to the venue's limit — Section 3 above carries a 356-word
      version for a 350-word cap, and says what to cut for 250
- [x] `make_numbers.py` reports 0 not-found entries (243 figures checked, 29
      by eye; verified by mutating a printed figure and seeing the check fail)
- [x] `main.log` reports 0 Overfull boxes — one of these clipped a whole table
      column, undetected, through three referee passes
- [ ] ORCID registered and added to the title block
- [ ] every figure legible at print size, and Figures 1–3 captioned with the
      sample and the resolver version they depict — the captions name the run
      and the query count; legibility on the printed page still wants a human
      eye, which is why this stays open
- [x] cover letter leads with the finding that cuts against the paper's own
      numbers, then names the two remaining central limitations
- [ ] `paper/manuscript/RESPONSE_TO_REFEREES.md` brought forward as the basis
      of the response letter
- [ ] title shortened if the venue caps it — the full title is 266 characters,
      which some submission forms refuse. A short form that keeps the finding:
      “Declared attribution errors in BRENDA kinetic-constant lookups are a
      lower bound: a commentary keyword filter removes most, a rule-based
      resolver adds no measurable advantage” (178 characters)

## 6. What to expect

A fair referee will ask for adjudication and will be right to. Expect major
revision at the venues in the good-fit rows, and expect the first round to
focus almost entirely on the ground truth rather than on the statistics, which
four passes have now worked over. The statistics most likely to draw a comment
are the enzyme-cluster bootstrap's point mass at zero (Section 5.7, with the
arithmetic) and the absence of a pre-specified equivalence margin, which the
paper acknowledges and does not paper over.
