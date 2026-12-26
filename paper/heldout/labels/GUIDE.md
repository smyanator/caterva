# The labelling guides the AI annotators were given

Both are quoted word for word from the instructions the annotators received on
2026-12-24 (main set) and 2026-12-26 (supplement). Added to the repository on
2026-12-26, after the labels were made and scored; the rescoring step pointed
out that they were missing.

## Main set (1,044 tasks, `annotator_A/`, `annotator_B/`)

> For each task line you get: id, EC number, enzyme name, quantity (Km/kcat/Ki), query_organism, query_compound, row_organism, row_compound, row_value, row_commentary.
> Give four fields:
> 1. organism_match: yes if row_organism is the same species as query_organism (strain or subspecies of the same species = yes); no otherwise.
> 2. compound_match: "same" if row_compound is the same chemical entity as query_compound (exact name, a synonym, or a stereo-descriptor form of the same compound, e.g. L-lactate vs (S)-lactate); "different" if it is another compound (including a derivative, a longer name merely containing the query name, an analogue, a different stereoisomer, or a different salt-independent species such as NADH vs NAD+); "unsure".
> 3. row_status, from the commentary: "variant" if the row was measured on a protein that is not the natural enzyme sequence — point mutant, deletion/insertion/truncation, chimera, fusion; "tagged" if the only stated alteration is an affinity/fusion tag on an otherwise wild-type recombinant enzyme; "isozyme" if the commentary names a specific isozyme/isoform/subunit form; "altered" if the assay or preparation is non-standard in a way that changes the constant — immobilised enzyme, detergent or organic co-solvent, D2O, presence of an inhibitor/activator/denaturant, non-physiological pressure, chemically modified enzyme; "usable" if the commentary states wild-type/native/recombinant enzyme or only ordinary conditions (pH, temperature, cosubstrate, buffer) or is empty; "unsure".
> 4. note: under 15 words, only when not obvious.
> Judge each line on its own text. Do not try to be consistent with any tool. Write output as TSV with header: id<TAB>organism_match<TAB>compound_match<TAB>row_status<TAB>note, one line per input id, same order, every id present.

## Supplement (55 tasks, `supplement_annotator_A/`, `supplement_annotator_B/`)

> For EACH task line decide three labels, by reading the row yourself (no scripts that classify by keyword, no Caterva code):
> - organism_match: yes / no / unsure — is the row's organism the query organism (same species; a strain or subspecies of the query species counts as yes)?
> - compound_match: same / different / unsure — is the row's compound the query compound (synonyms and stereo-unspecified names of the same compound count as same; a different compound, a derivative, or a longer name that merely contains the query name is different)?
> - row_status: usable / variant / tagged / isozyme / altered / unsure —
>   usable: wild-type (or recombinant wild-type) enzyme under ordinary assay conditions;
>   variant: a mutant or engineered protein (point mutation, deletion, truncation, chimera) — note a mutation in the SUBSTRATE (e.g. a tRNA or peptide substrate variant) is not an enzyme variant;
>   tagged: wild-type sequence carrying a tag or fusion partner, or an isolated domain;
>   isozyme: the row is explicitly one named isozyme/isoform among several;
>   altered: enzyme preparation or assay altered so the constant is not the ordinary one (immobilised, chemically modified, denaturant, non-physiological cosolvent, extreme pH or temperature stated as such, apparent value in whole cells);
>   unsure: cannot tell (including predicted/computed values and rows that are not the quantity asked).

## The two guides are not the same

The supplement's guide was rewritten, not copied, and three classes moved:

| case | main guide | supplement guide |
|---|---|---|
| fusion protein | variant | tagged |
| isolated domain | variant (a truncation) | tagged |
| apparent value in whole cells | not mentioned | altered |

On the headline measure the first two make no difference: the protocol error
counts variant and tagged alike. The third can add an error in the supplement
that the main set would not have counted. The two sets are reported apart, and
the "main + supplement (post hoc)" line mixes the two guides.

Annotator B of the supplement was also told to work bottom to top and to ask
what a sceptical reviewer would object to; annotator A was not.
