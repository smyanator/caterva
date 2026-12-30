# Labelling guide, third held-out benchmark

Fixed before any page of this sample was read. It is the second benchmark's
guide with one class added (marked ++): a sequence variant the row presents as
a natural one. The second benchmark had no label for it and ten of forty errors
turned on it, so it is decided here rather than after the fact.

For each task line you get: id, ec, enzyme_name, quantity (Km/kcat/Ki),
query_organism, query_compound, row_organism, row_compound, row_value,
row_commentary. Read each line yourself and judge it on its own text. Do not
classify by a keyword script, and do not open any other file of the repository.

1. **organism_match**: `yes` if row_organism is the same species as
   query_organism (a strain or subspecies of it counts); `no` otherwise;
   `unsure`.
2. **compound_match**: `same` if row_compound is the same chemical entity as
   query_compound (exact name, synonym, or a stereo-descriptor form of the same
   compound, such as L-lactate and (S)-lactate); `different` if it is another
   compound, including a derivative, an analogue, a longer name that merely
   contains the query's, another stereoisomer, or another redox or
   phosphorylation state (NADH and NAD+); `unsure`.
3. **row_status**, from the commentary, the first that applies:
   - `computed` the value was predicted, modelled or docked, not measured;
   - `variant` the protein is not the natural sequence and the change was made
     in the laboratory: point mutant, deletion, insertion, truncation, isolated
     domain, chimera, fusion to another protein. A mutation in the SUBSTRATE (a
     tRNA or peptide variant) is not one;
   - ++ `allele` the row names a sequence variant it presents as a natural one:
     a polymorphism, an allele, an isolate's or a patient's variant, written as
     residues and positions ("variant I22/S175", "the A222V allele") with
     nothing saying it was engineered. If the text says or plainly implies the
     change was made in the laboratory, it is `variant`, not `allele`; if you
     cannot tell which, write `allele`;
   - `tagged` the only alteration stated is an affinity tag on an otherwise
     wild-type enzyme;
   - `altered` the assay or preparation is non-standard in a way that changes
     the constant: immobilised or chemically modified enzyme, detergent or
     organic co-solvent, D2O, an inhibitor, activator or denaturant present,
     non-physiological pressure, an apparent value in whole cells, a partner
     protein added, enzyme from organisms or cells under an experimental
     treatment. A metal ion, cosubstrate or buffer the assay needs is ordinary.
     A Ki row's own inhibitor is not an alteration;
   - `isozyme` the commentary names one isozyme, isoform or subunit form;
   - `usable` wild-type, native or recombinant enzyme, or only ordinary
     conditions (pH, temperature, cosubstrate, buffer), or empty;
   - `unsure`.
4. **note**: under 15 words, only when not obvious.

Output: TSV with the header
`id<TAB>organism_match<TAB>compound_match<TAB>row_status<TAB>note`, one line per
task, same order, every id present.
