# Development-set benchmark of kinetic-constant retrieval

`run_devset.py` asks, of every saved BRENDA page in the repository, every
question the page can answer, and records what three retrieval policies
return: a naive first-hit scraper (B1), a first-hit with exact organism and
compound filters (B2), and Caterva's resolver (C). It runs offline and writes
the same bytes every time.

    .venv/bin/python paper/benchmark/run_devset.py

About six minutes on four cores (the recorded hexokinase page is 3.7 MB and
is re-parsed for every query). Results go to `paper/results/`:

| file | what |
|---|---|
| `devset_rows.csv` | every parsed row, with each classifier label |
| `devset_queries.csv` | one line per query: the row B1, B2 and C each returned, scored |
| `devset_isoform.csv` | the hand-labelled hexokinase check |
| `devset_summary.json` | counts, denominators, Wilson 95% intervals, per page and per quantity |
| `devset_summary.md` | the same as tables |

The numbers are in `devset_summary.md`. None is repeated here, so this file
cannot go stale against them. The exact definitions of rows, labels, queries,
policies and scores are the script's docstring.

## What this is not: read before quoting a number

**1. It is a development set.** The pages are the fixtures the resolver's
guards were written and debugged against (`Tests/fixtures/*.html`,
`Tests/fixtures/recorded/brenda_2.7.1.1.html.gz`). Many guards exist
*because* a wrong row was once returned from one of these pages; the comments
in `Tests/fallback_logic.py` and `Tests/brenda_client.py` name the rows. C's
result here is therefore an upper bound of unknown looseness, not an estimate
of how it does on a page it has never seen. No held-out page is evaluated.

**2. The labels are the tool's own classifiers, so C is partly judged by
itself.** A returned row is called a variant by
`protein_variant.classify`, an altered preparation by
`enzyme_preparation.classify`, a construct by `row_form.construct_of`, a wrong
compound by `brenda_client.substrate_matches`, a wrong organism by
`brenda_client.organism_matches`. C uses those same functions to choose its
row. So:

- "C returned no mutant" means only that C's filter agrees with C's filter. A
  mutant the lexicon does not recognise is labelled usable, and returning it
  is scored as clean, for all three policies alike.
- A classifier false positive is scored as a true error for B1 and B2 and as
  a correct refusal for C. One case is visible in the output: the tobacco
  hexokinase rows whose commentary reads "recombinant isozyme hexokinase 2"
  are labelled `variant_isozyme`, C refuses them as variants, and that is
  counted as a correct refusal. Whether it is one is a biochemical question
  this benchmark does not answer.
- "Named isozyme" is counted under variant-returned because the classifier
  files it there. An isozyme is a wild-type protein; whether returning one
  for a question that named none is an error is a matter of definition. The
  two kinds are reported on separate lines for that reason.
- The baselines' errors are less circular than C's cleanliness: a row whose
  organism cell differs from the one asked for, or whose compound name is a
  different string, can be checked by eye in `devset_queries.csv`.

The comparison that is least self-referential is the hand-labelled set (see
below), and it is tiny.

**3. Small N, and smaller than it looks.** Twelve pages, five enzymes
(EC 1.1.1.27, 2.7.1.1, 3.1.1.7, 3.4.21.1, 3.4.21.4; the two proteases have one
small page each). One page, the recorded hexokinase
page, supplies most rows and most queries; the summary gives every table with
and without it. Queries are not independent: many share a compound, B1 returns
the same first row for all of them, and the summary states how many distinct
rows each policy returned. Most queries have exactly one row for their
organism and compound, where B2 and C can only return that row or refuse;
the summary separates those from the queries where a choice is made. The
Wilson intervals treat queries as independent and are too narrow for that
reason. Eleven of the twelve pages are unit-test fixtures of at most 87 kB (the
recorded page is 3.7 MB), two of them synthetic layouts with no EC number.

**4. The query set is derived from the pages.** Every query has, by
construction, at least one row with exactly its organism and compound. The
benchmark therefore never asks for something the page does not hold, never
tests a misspelt compound, a synonym, or an organism absent from the page,
and B2 can never fail to answer or return the wrong organism or compound.
Real questions are not distributed this way.

**5. B1 and B2 are strawmen of our own making.** They are not measurements of
any existing tool or of what people do with BRENDA's web filters. B1 is the
simplest scraper one could write; B2 approximates a careful user of exact
filters who takes the first row. Neither takes a median, reads commentary, or
refuses. "First row" depends on the order Caterva's parser yields rows.

**6. No label says a value is right.** Nothing here compares a returned
number with the paper it cites. "Clean" means "the row's own BRENDA
commentary does not say it is a variant or an altered preparation, and its
organism and compound are the ones asked for". Among several clean rows C
picks a median row and the baselines pick the first; this benchmark has no
opinion on which is the better value, and rows measured with an inhibitor
present, at an unusual pH, or as a K0.5 are not labelled at all.

**7. BRENDA is a secondary source.** Every row is a curator's transcription
of a paper, with a free-text commentary the curator was not required to fill.
The labels read that commentary, not the paper. A row silent about its
protein is "unstated", and unstated is treated as usable.

**8. The resolver was run without its network checks.** It asks NCBI Taxonomy
and PubChem about words in the commentary (biological source, buffer and
effector identity). Every such request is refused here and counted per query
(`c_network_requests_refused`), so those checks ran in their "could not be
checked" state. `--http-recorded Tests/fixtures/recorded/http --tag
_http_recorded` answers the few requests that have a committed recording; the
recordings were made for other payloads and cover only part of what is asked.
A live run could select differently.

## Pages the product path cannot be driven on

C is `fallback_logic.resolve_kinetic_value` called directly with the saved
page as its `html_provider`, configured as `scripts/report_lab.py` configures
it for `cite.py --fixture`. Two pages cannot go through `cite.py --fixture`
itself: `brenda_mixed_tables_fixture.html` and
`brenda_ldh_no_tab_structure_fixture.html` print no EC number and
`report_lab.fixture_reader` refuses them ("contains no EC number"). They are
synthetic layout fixtures; here they are given EC 1.1.1.27, the EC their own
test passes. On the second, the parser finds no table container, scans the
whole page, flags every row, and the resolver returns nothing: its three
queries are the same single row seen once per quantity.

The parser does not yield every numeric row of a table: it drops rows whose
organism cell is not binomial-shaped and a range row beside a single-value
row. `devset_summary.md` gives, per table, the numeric rows in the container
and the rows parsed. Dropped rows define no query and no policy can return
them.

## The hand-labelled set

`Tests/fixtures/labelled/ec_2.7.1.1_homo_sapiens_glucose_km_isozymes.tsv`
labels the 25 human D-glucose Km rows of the recorded hexokinase page with
the isozyme each belongs to, read by a person from the row and the paper's
title. It is the only label here not produced by Caterva's classifiers. It
bears on one query of the main set, plus four asked here with
`isoform=` set to each labelled isozyme's name. That is five resolver calls
on one enzyme in one organism: an illustration, not a rate. The labelled set
was written for this page while the isoform rule was being built, so it is
development data too.

## Data

BRENDA's values, commentary and reference ids are licensed CC BY 4.0 (Chang
et al. 2021, Nucleic Acids Res. 49:D498, doi:10.1093/nar/gkaa1025) and are
reproduced in the CSV files under that licence.
