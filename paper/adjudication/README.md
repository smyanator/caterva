# Adjudication packet

For a biochemist who has agreed to check whether BRENDA rows say what an AI
annotator said they say. Everything here is generated; nothing in `packet/`
should be edited except the four answer columns of a `worksheet.tsv`.

```bash
.venv/bin/python paper/adjudication/build_packet.py
```

```bash
.venv/bin/python paper/adjudication/score_adjudicated.py paper/adjudication/packet/sample3/worksheet.tsv
```

## Why you are being asked

The paper this supports measures how often an automated BRENDA lookup returns a
constant that was measured on something other than the enzyme asked for: a
mutant, a tagged construct, an isozyme, an altered preparation. Every rate in
it rests on labels an AI annotator produced by reading each row's BRENDA
commentary. **No human has checked one of those labels against the paper the
row came from.** So the paper reports rates of *commentary-labelled*
attribution error, says so in its title and abstract, and names your work as
the next step rather than as a refinement.

Two things follow, and they are the reason the packet is shaped as it is.

First, the labels and the methods being compared read **the same words**. A
keyword filter looks for "mutant" in the commentary; the annotator read the
same commentary. Any policy that reads the commentary therefore scores well by
construction, and the only way to find out by how much is to read the papers.

Second, and worse, checking only the rows a method got *wrong* measures nothing
but the annotator's false positives. The error that actually harms a user is
the one nobody declared: a row whose commentary is silent and whose paper says
the protein carried H48A. The packet draws those rows too (tier 2 below). As
things stand that rate is unmeasured, and the paper says it is unmeasured.

## What is in the packet

| Sample | Rows | Decide a score | Labelled usable | Annotator A audit |
|---|---|---|---|---|
| `sample1` | 453 | 303 | 100 | 50 |
| `sample2` | 325 | 175 | 100 | 50 |
| `sample3` | 299 | 149 | 100 | 50 |
| **total** | **1077** | 627 | 300 | 150 |

The three reasons a row is here, which `key.tsv` records and the worksheet does
not show you:

1. **It decides a score.** Its label is why some method counts as right or
   wrong on some query. Every published number follows from these rows and the
   methods' answers; a person who checks them has checked the result.
2. **It was labelled usable.** Every annotator called it a plain row of the
   enzyme asked for. The paper counts it as a correct answer. Nobody has
   checked one. These are the controls, and the undeclared-error rate comes
   from them and from nothing else.
3. **Annotator A audit.** A sample drawn by the seed alone. After the second
   sample was scored, the twenty rows the two annotators disagreed on were
   reviewed and nine of annotator B's labels were found to contradict the row's
   own words. Annotator A carries every primary result and has been checked on
   exactly those nine rows. This tier is how A gets the same treatment.

1077 rows is more than one sitting. **You may stop anywhere.** The worksheet is
in an order fixed by the sample's seed and carries no hint of which tier a row
belongs to, so any prefix is an unbiased subsample of the whole packet — except
at the very front, where the rows the registered primary outcome rests on are
placed deliberately so that stopping early cannot lose them. Knowing that the
first few matter is not knowing how to judge them, which is the only thing the
blinding protects. If you want a smaller packet from the start:

```bash
.venv/bin/python paper/adjudication/build_packet.py --usable 40 --audit 20
```

## What to do

**Do not open `REVISION_RULE.md` or `key.tsv` until you have finished a worksheet.** It holds the AI
labels, which arms returned the row, and the tier. Reading it first makes the
exercise worthless, and nothing else protects against that.

For each row in `worksheet.tsv`, fill in four columns from the row's own text
and from the paper:

- `organism_match` — is the row's organism the one asked for? `yes` / `no` / `unsure`
- `compound_match` — is the row's compound the one asked for? `same` / `different` / `unsure`
- `row_status` — one of:
  - `usable` — the natural, untagged enzyme of that organism in an ordinary assay
  - `variant` — a mutant, a truncation, a chimera
  - `allele` — a sequence variant the row presents as natural rather than made in a laboratory
  - `tagged` — otherwise unchanged, but carrying a tag or fusion partner
  - `isozyme` — a named isozyme the query did not ask for
  - `altered` — immobilised, in detergent, in D2O, with an inhibitor present, and the like
  - `computed` — not measured: docked, predicted, estimated, simulated
  - `unsure` — the row and the paper together do not settle it
- `note` — free text, no tabs. **Write `paper read` if you read the paper**, because
  a judgement made from the commentary alone is the same judgement the AI made
  and is not independent evidence about it. The scorer counts these separately.

`labels/GUIDE.md` in each sample's folder holds the definitions the annotators
were given. Read it, and disagree with it where it is wrong: a definition the
guide got wrong is itself a finding, and `DEVIATIONS.md` is where it would go.

Each row gives the citation and, for about nine in ten, a PubMed link. The
rest say so: BRENDA did not serve a References table for 14 of the 199 stored
pages, so for 189 rows the paper cannot be named from the repository. Look
those up from the enzyme's BRENDA page, or leave them `unsure` and say why.

## When you are done

```bash
.venv/bin/python paper/adjudication/score_adjudicated.py paper/adjudication/packet/sample3/worksheet.tsv --json report.json
```

It reports agreement with each AI annotator with Cohen's kappa on the error
verdict (raw agreement flatters a label set that is nearly all one class), a
per-status confusion against annotator A, what your labels do to each method's
counts **on the adjudicated rows only**, and the undeclared-error bound your
tier-2 rows earn. With no undeclared error found in 100 checked rows the
one-sided 95% bound is 3%, which is about the size of the differences the paper
reports; that is why 100 is the default and why a smaller packet buys a looser
bound rather than the same answer sooner.

It recomputes no published number. The paper's own scorers stay the authority
for the paper; this says what your reading would do to them. Changing a
published result takes re-running `benchmark.py score` with your labels in
place of an annotator's, and the protocols require that to be reported as a new
analysis rather than as the registered one.

## Files

| File | What it is |
|---|---|
| `build_packet.py` | builds everything under `packet/` |
| `references.py` | the bibliography of a stored BRENDA page, by reference id |
| `score_adjudicated.py` | reads a filled worksheet back |
| `packet/<sample>/worksheet.tsv` | the rows, blinded; fill in the last four columns |
| `packet/<sample>/rows.md` | the same rows, to read rather than to fill in |
| `packet/<sample>/key.tsv` | the labels, arms and tiers — **after**, not before |
| `packet/packet.json` | what was drawn, with the counts above |

Everything is read from committed files and nothing is fetched. Re-running
`build_packet.py` reproduces the same draw from the same seeds; it overwrites
`worksheet.tsv`, so copy a filled one somewhere else before you re-run it.
