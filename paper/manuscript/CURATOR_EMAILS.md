# Asking a curator to adjudicate 150 rows

Written 2026-12-31. The paper cannot be submitted until a qualified reader has
adjudicated some of the held-out labels: `main.tex` says so in Methods, quoting
the pre-registered protocol. These five emails are the attempt to find that
reader.

**Send all five the same day.** This is two to six weeks of mostly waiting, and
the reply rate on a cold academic email is low enough that one send is not an
attempt. None of these people owe you anything; each email is written so that
ignoring it costs them nothing and declining it is easy.

**Addresses are not filled in**, for two reasons. The authoritative address is
the corresponding-author line of the paper named in each section, which is where
it is correct and current rather than where I remembered it; and this file is in
a public repository, so your own address belongs in your mail client, not here.
Replace `[your address]` before sending, and do not commit it.

**What every email must say, because it is true:** you are in high school, the
labels were produced by an AI assistant, nobody has checked them, and you are
asking for unpaid expert time. Saying so first is not modesty, it is the only
reason a curator should trust the rest of the message. An email that hides it
and is found out has cost you the one thing you are asking for.

---

## 1. SABIO-RK — Ulrike Wittig, Maja Rey, Wolfgang Müller (HITS, Heidelberg)

**Send this one first.** They are the strongest fit by a distance: the paper's
only independent measurement is against their curation, they wrote "Challenges
for an enzymatic reaction kinetics database" (Wittig et al., 2014, *FEBS J*)
about exactly this problem, and their data were used here under a licence that
asks for citation. Address from Rey et al., "SABIO-RK in 2027", *Nucleic Acids
Research* (doi:10.1093/nar/gkag1118).

> **Subject:** 25.6% of BRENDA rows we compared to SABIO-RK carried an undeclared mutation or tag
>
> Dear Dr Wittig, Dr Rey and Dr Müller,
>
> I am a high-school student finishing a study of how often an automated lookup
> of BRENDA returns a kinetic constant that was measured on a mutant or a tagged
> construct, as though it were the unmodified enzyme's. I used SABIO-RK as the
> independent check, cited as your 2018 and 2027 papers.
>
> That check is why I am writing. On the 43 rows whose primary paper SABIO-RK
> had also curated, 11 (25.6%) carried a tag or a mutation that the BRENDA
> commentary never mentions — and every one of the disagreements ran in that
> direction. Your curation is the only reason I can say my error rates are lower
> bounds rather than estimates.
>
> I need an expert to check my labels before I submit, and my protocol forbids
> submission until that is done. The labels were produced by an AI assistant and
> no human has adjudicated them. I have prepared 150 rows — no labels, no
> indication of which system got them right, each with the row, the query and the
> commentary; 99 of the 150 also carry a link to the paper the value came from.
> Reading them is about four hours.
>
> If that is of any interest I will send the file and a one-page guide. If it is
> not, a pointer to someone better placed would help me just as much, and I will
> not write again.
>
> With thanks for SABIO-RK, which made the only independent part of this work
> possible,
>
> Smyan Reddy
> Lambert High School
> [your address]

---

## 2. BRENDA — Lorenz Christian Reimer, Boyke Bunk, Julia Koblitz (Leibniz Institute DSMZ)

BRENDA is now at the **Leibniz Institute DSMZ**, not TU Braunschweig — I checked
the site, which lists `contact(at)dsmz.de` and a ticket system. Address the
people, not the ticket queue: from Hauenstein et al., "BRENDA in 2026", *Nucleic
Acids Research*. This paper measures a weakness in their resource, so say that
plainly and early; a curator who feels ambushed will not reply twice.

> **Subject:** A measurement of mutant-attribution in automated BRENDA lookups — asking you to check it before I publish
>
> Dear Dr Reimer, Dr Bunk and Dr Koblitz,
>
> I am a high-school student who has measured how often a program that fills a
> kinetic model from BRENDA returns a constant measured on a mutant or a tagged
> construct as if it were the wild-type enzyme's. Across three samples — 1,973
> queries on 199 enzymes — a naive organism-and-compound match did so in 11 to
> 15% of answers, and in over a third of queries where several rows matched.
>
> I want to be straight about what that is and is not. The cause is not an error
> in BRENDA: in almost every case the commentary field says the protein was
> modified, and the lookup ignored it. The finding is about programs that read
> your resource carelessly, and the paper says so. It also reports that a
> four-word filter on the commentary performed as well as a fourteen-rule
> engine, which I think is useful to anyone building tools over BRENDA.
>
> Before I submit I need someone who knows this data to check my labels. They
> were made by an AI assistant and no human has adjudicated them, which my own
> protocol treats as disqualifying. I have 150 rows prepared — unlabelled, each
> with the commentary, and 99 of them with a link to the source paper — and
> reading them takes about four hours.
>
> If you would rather see the manuscript before deciding, I will send it. If
> this is not something you have time for, I understand, and I would welcome a
> correction to anything above.
>
> Smyan Reddy
> Lambert High School
> [your address]

---

## 3. Chalmers / DTU — Eduard Kerkhoven, Jens Nielsen (DLKcat)

They built a large kcat dataset from BRENDA and hit the mutant problem directly;
the paper cites them for it. They care because mutant contamination propagates
into every enzyme-constrained model trained on such data. Address from Li et al.,
"Deep learning based kcat prediction", *Nature Catalysis* (2022).

> **Subject:** How much of a BRENDA-derived kcat set is mutant-attributed — 150 rows, four hours
>
> Dear Dr Kerkhoven and Dr Nielsen,
>
> Your 2022 *Nature Catalysis* paper is one of the reasons I started this. I am
> a high-school student who has measured how often an automated BRENDA lookup
> returns a mutant's or a tagged construct's constant as the wild-type enzyme's:
> 11 to 15% across three samples of 1,973 queries, and over a third where
> several rows match the query.
>
> Two results may bear on work like DLKcat. First, a four-word filter on the
> commentary field removed most of the error, and a fourteen-rule engine I wrote
> did no better — on one sample it did worse. Second, checking against SABIO-RK's
> independent curation, a quarter of apparently clean rows carried an undeclared
> mutation or tag, so every rate is a lower bound.
>
> My labels were produced by an AI assistant and no expert has checked them. I
> have 150 unlabelled rows prepared, each with its commentary and 99 of them
> with the source paper, about four hours of reading. If anyone in your group would look at them I
> would be grateful, and I would acknowledge or credit the work however you
> prefer.
>
> Smyan Reddy
> Lambert High School
> [your address]

---

## 4. IIT Madras — Arnab Roy and colleagues (SKiD)

They published a structure-oriented kinetics dataset in 2025 and had to make the
same wild-type-versus-variant decisions. A group that has just done this work
by hand is unusually cheap to ask, because they already have the judgement
loaded. Address from Krishnan et al., *Scientific Data* (2025).

> **Subject:** You curated wild-type vs variant for SKiD — would you check 150 rows of mine?
>
> Dear Dr Roy and colleagues,
>
> I cite SKiD in a study of attribution error in automated enzyme-kinetics
> lookups, and I am writing because you have recently done by hand the exact
> judgement I need checked.
>
> I measured how often a naive BRENDA lookup returns a constant from a mutant or
> tagged construct as the unmodified enzyme's: 11 to 15% across three samples,
> 1,973 queries, 199 enzymes. The labels were produced by an AI assistant run
> twice as two annotators, and no human has adjudicated them — which my
> pre-registered protocol says must happen before submission.
>
> I have prepared 150 rows: no labels, no arm, seed-fixed order, each with the
> row, the query and the BRENDA commentary, and 99 of the 150 with a link to
> the source paper. The
> question per row is only whether the protein the value was measured on was the
> unmodified enzyme. It is about four hours.
>
> If that is not something you can take on, I would still value a sentence on
> how you drew the line for SKiD, which I would cite.
>
> Smyan Reddy
> Lambert High School
> [your address]

---

## 5. A local enzymology lab

The weakest fit and the highest reply rate, because proximity and a student
asking beat topical fit for this kind of request. Any biochemistry faculty
member at a university near you whose work involves purified enzyme kinetics.
Write to one named person, not a department address, and read one of their
papers first — the specific sentence is what separates this from spam.

> **Subject:** Four hours of an enzymologist's time, for a high-school research project
>
> Dear Professor [name],
>
> I am a high-school student at Lambert High School, and I am asking for about
> four hours of your expertise.
>
> I have measured how often automated lookups of the BRENDA enzyme database
> return a kinetic constant that was actually measured on a mutant or a tagged
> construct. Across 1,973 queries on 199 enzymes it happens in roughly one
> answer in eight. The work is finished, the analysis is reproducible, and the
> manuscript is written.
>
> It cannot be submitted. My labels were produced by an AI assistant, nobody
> with biochemical training has checked them, and the protocol I registered
> before collecting the data says an expert must adjudicate them first. I would
> rather not submit than quietly drop that requirement.
>
> What I need is someone to read 150 rows and say, for each, whether the protein
> the value came from was the unmodified enzyme. They are unlabelled and in a
> fixed random order, each with the BRENDA commentary, and 99 of them with a
> link to the paper it came from.
>
> I would acknowledge the work, or offer authorship if you would want it. If you
> would rather point me to a graduate student or another lab, that would help
> too.
>
> Smyan Reddy
> Lambert High School
> [your address]

---

## Which 150, and what they can and cannot settle

The packet holds 1,077 rows in three tiers, and the tier is in `key.tsv`, not in
the worksheet the reader sees:

| tier | rows | with a source paper |
|---|---|---|
| annotator A audit | 150 | 99 (66%) |
| labelled usable | 300 | 221 (74%) |
| decides a score | 627 | 510 (81%) |

**Ask for the 150-row audit tier.** It checks annotator A, who carries every
primary result in the paper, so it is the smallest set that addresses the
protocol's stop condition.

Be honest with yourself about its limit. A row with no source paper can only be
read against the same commentary the labels came from, so adjudicating those 51
cannot break the circularity — it tests whether the annotator read the
commentary correctly, not whether the commentary matched the enzyme. Only the 99
linked rows do that. If a curator offers more time, the 300 consensus-usable
rows are the higher-value ask: 221 of them are checkable against a paper, and
they bound the undeclared error, which is the one quantity the paper currently
cannot name and which SABIO-RK reaches on only 43 rows.

## After a yes

1. Send `paper/adjudication/packet/sample*/worksheet.tsv` and the one-page guide
   in `paper/adjudication/README.md`. Send the worksheet, never `key.tsv`.
2. Agree first what they get: acknowledgement, or authorship if they want it.
   Decide before they start, not after.
3. Score with `paper/adjudication/score_adjudicated.py`. If adjudication moves
   the headline rates, the paper reports the adjudicated numbers — whichever way
   they move, including if they make the resolver look worse.
4. Then tick item 1.1 in `SUBMISSION_GUIDE.md`, and the submission is unblocked.

## If every one of them says no, or nobody answers

Do not delete the protocol sentence. It is in git with a timestamp, so removing
it is a recoverable act of dropping a pre-registered stop condition, which is
worse than anything it currently costs you. Two honest routes remain: adjudicate
the 300 consensus-usable rows yourself and claim only what that supports — that
the annotations faithfully reflect the commentary, not that the commentary
reflects the enzyme — or post it as a preprint, labelled as having unadjudicated
labels, and let the adjudication arrive as correspondence.
