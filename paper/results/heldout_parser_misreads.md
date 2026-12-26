# Held-out pages: what Caterva's table parser did not read, or read wrongly

Written by `paper/heldout/enumerate_page_queries.py` on 2026-12-24 (UTC), after the
held-out results were seen, in answer to check 2 of `paper/heldout/AUDIT.md`.
PROTOCOL.md says a parser failure on a held-out page counts against policy C and is
reported as such. `paper/results/heldout_run_meta.json` lists `parse_failures: []`
because it counts exceptions only. This file counts the silent ones.

The page side is `paper/heldout/page_reader.py`, which imports nothing from Caterva.
The parser side is `paper/results/heldout_rows.csv` as committed (the rows of
`parse_brenda_km_html(..., target_organism=None)`). Rows are aligned per table, in
order, on the number and the first reference id. One line per affected page row is
in `paper/results/heldout_parser_misreads.csv`.

## Totals over the 39 pages

| count | rows |
|---|---|
| tables looked for (39 pages x Km, kcat, Ki) | 117 |
| tables present on a page | 94 |
| page rows (summary lines of collapsed groups, 441, not counted) | 3556 |
| of them with a value (number 3332, range 31) | 3363 |
| of them "additional information" (no value) | 193 |
| rows the parser yielded | 3191 |
| parser rows paired with a page row | 3191 |
| parser rows with no page row | 0 |
| page rows not yielded | 365 |
| of them with a value (number 155, range 17) | 172 |
| of them "additional information" | 193 |
| yielded rows whose organism cell differs from the page | 8 |
| yielded rows whose compound cell differs from the page | 18 |
| yielded rows with either cell misread | 25 |

Valued page rows not yielded: 172/3556 = 4.8% of page rows,
172/3363 = 5.1% of valued page rows.
An "additional information" row carries no value, so not yielding it loses no
measurement; those rows are counted above and are not listed below or in the CSV.

## Organism cells of the valued rows not yielded

| organism cell on the page | valued rows not yielded |
|---|---|
| Bacillus sp. (in: firmicutes) | 24 |
| Rattus sp. | 17 |
| Paenibacillus sp. | 12 |
| Anoxybacillus flavithermus subsp. flavithermus | 9 |
| Pseudomonas sp. | 9 |
| Corynebacterium sp. | 8 |
| Dictyostelium sp. | 8 |
| Halobacterium sp. | 8 |
| Burkholderia sp. | 6 |
| Flavobacterium sp. 92 | 6 |
| Vigna radiata var. radiata | 6 |
| Alcaligenes sp. | 5 |
| uncultured bacterium | 5 |
| Escherichia coli K-12 | 4 |
| Shigella sp. CD2 | 4 |
| Acinetobacter sp. | 3 |
| Rattus norvegicus | 3 |
| Rhizopus microsporus var. oligosporus | 3 |
| Acinetobacter sp. AC1-2 | 2 |
| Brassica rapa subsp. oleifera | 2 |
| Burkholderia sp. a13(2014) | 2 |
| Enterobacter sp. ACSS | 2 |
| Escherichia coli | 2 |
| Homo sapiens | 2 |
| Lupinus albus | 2 |
| Oryza sativa Japonica Group | 2 |
| Plasmodium falciparum 3D7 | 2 |
| Synechocystis sp. | 2 |
| unidentified | 2 |
| Achromobacter sp. | 1 |
| Aspergillus niger | 1 |
| Brassica sp. | 1 |
| Flavobacterium sp. | 1 |
| Leishmania donovani | 1 |
| Macropsalliota meleagris | 1 |
| Pareledone sp. | 1 |
| Penicillium oxalicum | 1 |
| Salmonella enterica subsp. enterica serovar Typhimurium | 1 |
| Schizosaccharomyces pombe | 1 |

## Per EC number and quantity

Tables with no affected row are left out.

| EC | quantity | page rows | parser rows | valued rows not yielded | rows with organism or compound misread |
|---|---|---|---|---|---|
| 2.7.8.2 | Km | 49 | 33 | 1 | 0 |
| 3.2.1.131 | kcat | 26 | 24 | 2 | 0 |
| 3.5.4.2 | Km | 68 | 64 | 4 | 0 |
| 3.5.4.2 | kcat | 54 | 51 | 3 | 0 |
| 2.7.1.165 | Km | 23 | 16 | 6 | 0 |
| 6.3.2.17 | Km | 255 | 246 | 9 | 0 |
| 3.5.4.38 | kcat | 10 | 9 | 1 | 0 |
| 6.3.1.21 | Km | 12 | 10 | 0 | 1 |
| 1.14.12.18 | Km | 29 | 24 | 5 | 0 |
| 1.14.12.18 | kcat | 21 | 18 | 3 | 0 |
| 1.1.3.17 | Km | 77 | 60 | 3 | 7 |
| 1.1.3.17 | kcat | 61 | 58 | 2 | 8 |
| 1.1.3.17 | Ki | 16 | 15 | 0 | 1 |
| 2.1.1.35 | Ki | 4 | 3 | 1 | 0 |
| 1.21.99.4 | Km | 79 | 56 | 17 | 0 |
| 1.21.99.4 | kcat | 4 | 0 | 2 | 0 |
| 3.1.3.26 | Km | 226 | 195 | 23 | 0 |
| 3.1.3.26 | kcat | 94 | 85 | 8 | 0 |
| 3.1.3.26 | Ki | 12 | 11 | 1 | 0 |
| 2.7.4.14 | Km | 132 | 127 | 4 | 0 |
| 2.7.4.14 | kcat | 30 | 26 | 4 | 0 |
| 2.7.1.82 | Km | 31 | 24 | 2 | 0 |
| 2.7.1.82 | Ki | 1 | 0 | 1 | 0 |
| 3.1.26.3 | Km | 34 | 24 | 1 | 0 |
| 3.1.26.3 | Ki | 1 | 1 | 0 | 1 |
| 6.1.1.16 | Km | 108 | 94 | 8 | 0 |
| 6.1.1.16 | kcat | 72 | 65 | 5 | 0 |
| 1.1.1.122 | Km | 37 | 34 | 3 | 7 |
| 7.2.2.13 | kcat | 5 | 3 | 1 | 0 |
| 7.1.2.1 | Km | 73 | 72 | 1 | 0 |
| 1.1.99.29 | kcat | 177 | 176 | 1 | 0 |
| 3.2.1.54 | Km | 137 | 88 | 21 | 0 |
| 3.2.1.54 | kcat | 86 | 57 | 29 | 0 |

## Cells misread

| page row | value | page organism | parser organism | page compound | parser compound | parser row |
|---|---|---|---|---|---|---|
| 6.3.1.21:km:p1 | 1.17 | Escherichia coli | Escherichia coli | Carbamoyl phosphate | recombinant enzyme, pH 8.0, 25°C, reaction with ADP | 6.3.1.21:km:r1 |
| 1.1.3.17:km:p4 | 0.11 | Arthrobacter globiformis | Arthrobacter globiformis | Betaine aldehyde | mutant S101C, pH 10, 25°C | 1.1.3.17:km:r4 |
| 1.1.3.17:km:p5 | 0.21 | Arthrobacter globiformis | Arthrobacter globiformis | Betaine aldehyde | mutant S101T, pH 10, 25°C | 1.1.3.17:km:r5 |
| 1.1.3.17:km:p6 | 0.39 | Fusarium oxysporum | Fusarium oxysporum | Betaine aldehyde | pH 9.5, 25°C | 1.1.3.17:km:r6 |
| 1.1.3.17:km:p7 | 0.54 | Arthrobacter globiformis | Arthrobacter globiformis | Betaine aldehyde | mutant S101V, pH 10, 25°C | 1.1.3.17:km:r7 |
| 1.1.3.17:km:p8 | 5.8 | Cylindrocarpon didymum | Cylindrocarpon didymum | Betaine aldehyde | unknown compound | 1.1.3.17:km:r8 |
| 1.1.3.17:km:p9 | 6.2 | Alcaligenes sp. | Betaine aldehyde | Betaine aldehyde | Alcaligenes sp. | 1.1.3.17:km:r9 |
| 1.1.3.17:km:p10 | 8.7 | Arthrobacter globiformis | Arthrobacter globiformis | Betaine aldehyde | unknown compound | 1.1.3.17:km:r10 |
| 1.1.3.17:kcat:p4 | 0.2 | Arthrobacter globiformis | Arthrobacter globiformis | Betaine aldehyde | mutant S101V, pH 10, 25°C | 1.1.3.17:kcat:r3 |
| 1.1.3.17:kcat:p5 | 0.7 | Arthrobacter globiformis | Arthrobacter globiformis | Betaine aldehyde | mutant S101C, pH 10, 25°C | 1.1.3.17:kcat:r4 |
| 1.1.3.17:kcat:p6 | 21 | Arthrobacter globiformis | Arthrobacter globiformis | Betaine aldehyde | mutant S101T, pH 10, 25°C | 1.1.3.17:kcat:r5 |
| 1.1.3.17:kcat:p7 | 42 | Arthrobacter globiformis | Arthrobacter globiformis | Betaine aldehyde | mutant S101A, pH 10, 25°C | 1.1.3.17:kcat:r6 |
| 1.1.3.17:kcat:p8 | 43 | Arthrobacter globiformis | Arthrobacter globiformis | Betaine aldehyde | mutant enzyme S101A, in 50 mM sodium diphosphate, pH 10.0, at 25°C | 1.1.3.17:kcat:r7 |
| 1.1.3.17:kcat:p9 | 133 | Arthrobacter globiformis | Arthrobacter globiformis | Betaine aldehyde | pH 10, 25°C | 1.1.3.17:kcat:r8 |
| 1.1.3.17:kcat:p10 | 133 | Arthrobacter globiformis | Arthrobacter globiformis | Betaine aldehyde | wild type enzyme, in 50 mM sodium diphosphate, pH 10.0, at 25°C | 1.1.3.17:kcat:r9 |
| 1.1.3.17:kcat:p11 | 133 | Arthrobacter globiformis | Arthrobacter globiformis | Betaine aldehyde | wild-type, pH 10, 25°C | 1.1.3.17:kcat:r10 |
| 1.1.3.17:ki:p2 | 2 | Rattus norvegicus | Rattus norvegicus | Betaine aldehyde | oxidation of choline is competitively inhibited | 1.1.3.17:ki:r2 |
| 3.1.26.3:ki:p0 | 0.0017 | Escherichia coli | Escherichia coli | Ethidium bromide | pH 8.0, 37°C | 3.1.26.3:ki:r0 |
| 1.1.1.122:km:p5 | 0.07 | Ovis aries aries | Ovis ariesaries | 6-deoxy-L-galactose | 6-deoxy-L-galactose | 1.1.1.122:km:r4 |
| 1.1.1.122:km:p8 | 1.5 | Ovis aries aries | Ovis ariesaries | 6-deoxy-L-galactose | 6-deoxy-L-galactose | 1.1.1.122:km:r7 |
| 1.1.1.122:km:p13 | 0.4 | Ovis aries aries | Ovis ariesaries | D-arabinose | D-arabinose | 1.1.1.122:km:r12 |
| 1.1.1.122:km:p17 | 7.3 | Ovis aries aries | Ovis ariesaries | D-arabinose | D-arabinose | 1.1.1.122:km:r16 |
| 1.1.1.122:km:p21 | 0.2 | Ovis aries aries | Ovis ariesaries | L-galactose | L-galactose | 1.1.1.122:km:r20 |
| 1.1.1.122:km:p26 | 0.01 | Ovis aries aries | Ovis ariesaries | NAD+ | NAD+ | 1.1.1.122:km:r25 |
| 1.1.1.122:km:p28 | 0.04 | Ovis aries aries | Ovis ariesaries | NAD+ | NAD+ | 1.1.1.122:km:r27 |

## Valued rows not yielded

| page row | value | compound | organism | commentary | reference |
|---|---|---|---|---|---|
| 2.7.8.2:km:p33 | 0.18 - 0.35 | CMP | Rattus norvegicus | 37°C, pH 8.5 | 644329 |
| 3.2.1.131:kcat:p13 | 1.3 | aldouronic acid | uncultured bacterium | pH 6, 37Â°C | 768338 |
| 3.2.1.131:kcat:p14 | 1.48 | aldouronic acid | uncultured bacterium | presence of Mg2+, pH 6, 37Â°C | 768338 |
| 3.5.4.2:km:p8 | 0.026 | 6-Chloropurine | Burkholderia sp. | pH and temperature not specified in the publication | 718906 |
| 3.5.4.2:km:p13 | 0.14 | 6-methoxypurine | Burkholderia sp. | pH and temperature not specified in the publication | 718906 |
| 3.5.4.2:km:p23 | 0.17 | adenine | Burkholderia sp. | pH and temperature not specified in the publication | 718906 |
| 3.5.4.2:km:p64 | 2 - 2.2 | adenine | Leishmania donovani |  | 172172 |
| 3.5.4.2:kcat:p4 | 0.42 | 6-Chloropurine | Burkholderia sp. | pH and temperature not specified in the publication | 718906 |
| 3.5.4.2:kcat:p9 | 2.2 | 6-methoxypurine | Burkholderia sp. | pH and temperature not specified in the publication | 718906 |
| 3.5.4.2:kcat:p39 | 56 | adenine | Burkholderia sp. | pH and temperature not specified in the publication | 718906 |
| 2.7.1.165:km:p4 | 0.056 | (R)-glycerate | Escherichia coli K-12 |  | 686769 |
| 2.7.1.165:km:p5 | 0.086 | (R)-glycerate | Escherichia coli K-12 |  | 686769 |
| 2.7.1.165:km:p12 | 0.121 | ATP | Escherichia coli K-12 |  | 686769 |
| 2.7.1.165:km:p14 | 0.2 | ATP | Escherichia coli K-12 |  | 686769 |
| 2.7.1.165:km:p15 | 0.212 | ATP | Synechocystis sp. |  | 686769 |
| 2.7.1.165:km:p19 | 0.043 | D-glycerate | Synechocystis sp. |  | 686769 |
| 6.3.2.17:km:p13 | 0.16 | 5,6,7,8-tetrahydrofolyl-beta-L-Ala-L-Glu | Corynebacterium sp. | L-Glu | 1075 |
| 6.3.2.17:km:p16 | 0.16 | 5,6,7,8-tetrahydropteroyl-beta-Ala-Glu | Corynebacterium sp. | L-Glu | 1005, 1079 |
| 6.3.2.17:km:p27 | 0.018 | MgATP2- | Corynebacterium sp. | ATP | 1075 |
| 6.3.2.17:km:p86 | 0.018 | 5,6,7,8-tetrahydropteroyl-beta-Ala-L-Glu | Corynebacterium sp. |  | 1009 |
| 6.3.2.17:km:p87 | 0.16 | 5,6,7,8-tetrahydropteroyl-beta-Ala-L-Glu | Corynebacterium sp. | L-Glu | 1009 |
| 6.3.2.17:km:p88 | 0.0021 | 5,6,7,8-tetrahydropteroyl-Glu | Corynebacterium sp. |  | 1005, 1009, 1079 |
| 6.3.2.17:km:p149 | 0.015 | ATP | Corynebacterium sp. |  | 1078 |
| 6.3.2.17:km:p151 | 0.018 | ATP | Corynebacterium sp. |  | 1005, 1079 |
| 6.3.2.17:km:p215 | 2 - 3 | L-glutamate | Homo sapiens | pH 8.5, 37ºC, MTXR5 cell subline | 651536 |
| 3.5.4.38:kcat:p3 | 0.01 - 1 | CCCA | Homo sapiens | mutant H29R, pH 7.5, 37°C | 769182 |
| 1.14.12.18:km:p6 | 0.058 | NADH | Pseudomonas sp. | recombinant, purified NADH: ferredoxin oxidoreductase component | 285290 |
| 1.14.12.18:km:p7 | 0.156 | NADPH | Pseudomonas sp. | recombinant, purified NADH: ferredoxin oxidoreductase component | 285290 |
| 1.14.12.18:km:p15 | 0.011 | biphenyl | Pseudomonas sp. | 10°C | 684582 |
| 1.14.12.18:km:p17 | 0.018 | biphenyl | Pseudomonas sp. | 4°C | 684582 |
| 1.14.12.18:km:p19 | 0.029 | biphenyl | Pseudomonas sp. | 25°C | 684582 |
| 1.14.12.18:kcat:p11 | 1.1 | biphenyl | Pseudomonas sp. | 4°C | 684582 |
| 1.14.12.18:kcat:p13 | 2.2 | biphenyl | Pseudomonas sp. | 10°C | 684582 |
| 1.14.12.18:kcat:p18 | 4.6 | biphenyl | Pseudomonas sp. | 25°C | 684582 |
| 1.1.3.17:km:p29 | 0.87 | choline | Alcaligenes sp. |  | 389720 |
| 1.1.3.17:km:p35 | 1.7 - 1.8 | choline | Alcaligenes sp. | enzyme immobilized in polyethylenimine-coated silica-monolith, apparent value, pH and temperature not specified in the publication | 712974 |
| 1.1.3.17:km:p38 | 2.1 | choline | Alcaligenes sp. | free enzyme, apparent value, pH and temperature not specified in the publication | 712974 |
| 1.1.3.17:kcat:p37 | 2.83 | choline | Alcaligenes sp. | enzyme immobilized in polyethylenimine-coated silica-monolith, apparent value, pH and temperature not specified in the publication | 712974 |
| 1.1.3.17:kcat:p38 | 3 | choline | Alcaligenes sp. | free enzyme, apparent value, pH and temperature not specified in the publication | 712974 |
| 2.1.1.35:ki:p2 | 0.0024 - 0.004 | S-adenosyl-L-homocysteine | Escherichia coli |  | 441362 |
| 1.21.99.4:km:p3 | 0.0067 | 3,3',5'-triiodothyronine | Rattus sp. | recombinant isoenzyme D2 (type II) from induced brain astrocytes with cosubstrate dithiothreitol KM: 18 mM | 639404 |
| 1.21.99.4:km:p4 | 0.065 | 3,3',5'-triiodothyronine | Rattus sp. | DTT 10 mM | 639414 |
| 1.21.99.4:km:p5 | 0.065 | 3,3',5'-triiodothyronine | Rattus sp. | type I, myocardial | 639414 |
| 1.21.99.4:km:p6 | 0.1 | 3,3',5'-triiodothyronine | Rattus sp. | DTT 20 mM | 639406 |
| 1.21.99.4:km:p7 | 0.1 | 3,3',5'-triiodothyronine | Rattus sp. | type I | 639406 |
| 1.21.99.4:km:p9 | 0.21 | 3,3',5'-triiodothyronine | Rattus sp. | DTT 10 mM | 639412 |
| 1.21.99.4:km:p10 | 0.21 | 3,3',5'-triiodothyronine | Rattus sp. | type I | 639412 |
| 1.21.99.4:km:p13 | 0.25 | 3,3',5'-triiodothyronine | Rattus sp. | DTT 30 mM | 639408 |
| 1.21.99.4:km:p14 | 0.25 | 3,3',5'-triiodothyronine | Rattus sp. | type I | 639408 |
| 1.21.99.4:km:p27 | 2.7 | 3,3',5'-triiodothyronine | Rattus sp. | type I mutant, exchange of selenocysteine by cysteine | 639408 |
| 1.21.99.4:km:p55 | 0.0002 - 0.0006 | L-thyroxine | Rattus norvegicus | isoform III, 37°C, pH 6.0 | 639401 |
| 1.21.99.4:km:p57 | 0.001 - 0.005 | L-thyroxine | Rattus sp. | type II | 639409 |
| 1.21.99.4:km:p59 | 0.002 - 0.0035 | L-thyroxine | Rattus norvegicus | isoform I, 37°C, pH 6.8 | 639401 |
| 1.21.99.4:km:p63 | 0.009 | L-thyroxine | Rattus sp. | DTT 20 mM | 639415 |
| 1.21.99.4:km:p64 | 0.009 | L-thyroxine | Rattus sp. | type II, thymus | 639415 |
| 1.21.99.4:km:p65 | 0.009 | L-thyroxine | Rattus sp. | 0.0105 mM during hypothyroidism | 639415 |
| 1.21.99.4:km:p72 | 0.003 | thyroxine | Rattus sp. |  | 639402 |
| 1.21.99.4:kcat:p0 | 0.000467 | 3,3',5'-triiodothyronine | Rattus sp. |  | 639403 |
| 1.21.99.4:kcat:p1 | 0.00107 | 3,3',5'-triiodothyronine | Rattus sp. | in hypothyroid medium | 639403 |
| 3.1.3.26:km:p12 | 0.49 - 2 | 1-naphthyl phosphate | Lupinus albus | pH 5.0, 35°C, phytase LP2 | 651559 |
| 3.1.3.26:km:p72 | 0.0104 | myo-inositol hexakisphosphate | Rhizopus microsporus var. oligosporus | pH 5.5 | 652593 |
| 3.1.3.26:km:p73 | 0.016 | myo-inositol hexakisphosphate | Pseudomonas sp. |  | 650907 |
| 3.1.3.26:km:p96 | 0.05 | myo-inositol hexakisphosphate | Bacillus sp. (in: firmicutes) | pH 7.0 | 653032 |
| 3.1.3.26:km:p118 | 0.15 | myo-inositol hexakisphosphate | Rhizopus microsporus var. oligosporus |  | 650907 |
| 3.1.3.26:km:p125 | 0.18 | myo-inositol hexakisphosphate | Shigella sp. CD2 | pH 5.5, 37°C, recombinant nonglycosylated enzyme expressed from Escherichia coli | 751936 |
| 3.1.3.26:km:p131 | 0.21 | myo-inositol hexakisphosphate | Enterobacter sp. ACSS | pH 2.5, 60°C | 750074 |
| 3.1.3.26:km:p132 | 0.22 | myo-inositol hexakisphosphate | Shigella sp. CD2 | pH 5.5, 37°C, recombinant glycosylated enzyme expressed from Pichia pastoris | 751936 |
| 3.1.3.26:km:p141 | 0.27 | myo-inositol hexakisphosphate | Brassica rapa subsp. oleifera | phytase 2 | 94799 |
| 3.1.3.26:km:p149 | 0.36 | myo-inositol hexakisphosphate | Brassica sp. |  | 94782 |
| 3.1.3.26:km:p151 | 0.37 | myo-inositol hexakisphosphate | Brassica rapa subsp. oleifera | phytase 1 | 94799 |
| 3.1.3.26:km:p153 | 0.382 | myo-inositol hexakisphosphate | uncultured bacterium | recombinant wild-type enzyme, pH 2.5, 40°C | 751304 |
| 3.1.3.26:km:p154 | 0.392 | myo-inositol hexakisphosphate | Bacillus sp. (in: firmicutes) |  | 692807 |
| 3.1.3.26:km:p155 | 0.4 | myo-inositol hexakisphosphate | Vigna radiata var. radiata |  | 94777 |
| 3.1.3.26:km:p156 | 0.405 | myo-inositol hexakisphosphate | uncultured bacterium | recombinant mutant enzyme, pH 2.5, 40°C | 751304 |
| 3.1.3.26:km:p157 | 0.42 | myo-inositol hexakisphosphate | Burkholderia sp. a13(2014) | pH 4.5, 50°C | 751236 |
| 3.1.3.26:km:p160 | 0.48 - 0.545 | myo-inositol hexakisphosphate | Penicillium oxalicum | pH 5.5, 55°C, sodium phytate | 751235 |
| 3.1.3.26:km:p161 | 0.51 | myo-inositol hexakisphosphate | uncultured bacterium | pH 2.0, 37°C, recombinant enzyme | 751302 |
| 3.1.3.26:km:p166 | 0.55 | myo-inositol hexakisphosphate | Bacillus sp. (in: firmicutes) |  | 650907 |
| 3.1.3.26:km:p169 | 0.65 | myo-inositol hexakisphosphate | Vigna radiata var. radiata |  | 94796 |
| 3.1.3.26:km:p170 | 0.65 | myo-inositol hexakisphosphate | Acinetobacter sp. AC1-2 | pH 5, 31°C | 775364 |
| 3.1.3.26:km:p190 | 0.054 | myo-inositol-1,2,3,4,5,6-hexakisphosphate | Oryza sativa Japonica Group | recombinant isozyme b, pH 5.0, 36°C | 716618 |
| 3.1.3.26:km:p197 | 0.8 - 11 | O-phospho-L-serine | Lupinus albus | pH 5.0, 35°C, phytase LP2 | 651559 |
| 3.1.3.26:kcat:p11 | 231 | myo-inositol-1,2,3,4,5,6-hexakisphosphate | Oryza sativa Japonica Group | recombinant isozyme b, pH 5.0, 36°C | 716618 |
| 3.1.3.26:kcat:p24 | 0.52 - 0.7 | myo-inositol hexakisphosphate | Aspergillus niger | mutant enzyme E228K, in 0.2 M glycine-HCl buffer at pH 3.5 and 37°C | 677668 |
| 3.1.3.26:kcat:p35 | 26.6 | myo-inositol hexakisphosphate | Bacillus sp. (in: firmicutes) | pH 7.0 | 653032 |
| 3.1.3.26:kcat:p41 | 51 | myo-inositol hexakisphosphate | Rhizopus microsporus var. oligosporus | pH 5.5 | 652593 |
| 3.1.3.26:kcat:p48 | 236.2 | myo-inositol hexakisphosphate | Burkholderia sp. a13(2014) | pH 4.5, 50°C | 751236 |
| 3.1.3.26:kcat:p60 | 720 | myo-inositol hexakisphosphate | Shigella sp. CD2 | pH 5.5, 37°C, recombinant glycosylated enzyme expressed from Pichia pastoris | 751936 |
| 3.1.3.26:kcat:p66 | 1640 | myo-inositol hexakisphosphate | Enterobacter sp. ACSS | pH 2.5, 60°C | 750074 |
| 3.1.3.26:kcat:p69 | 2230 | myo-inositol hexakisphosphate | Shigella sp. CD2 | pH 5.5, 37°C, recombinant nonglycosylated enzyme expressed from Escherichia coli | 751936 |
| 3.1.3.26:ki:p2 | 2.23 | myo-inositol hexakisphosphate | Acinetobacter sp. AC1-2 | pH 5, 31°C | 775364 |
| 2.7.4.14:km:p13 | 2 | cCMP | Dictyostelium sp. | pH 7.4, 37°C | 645162 |
| 2.7.4.14:km:p41 | 2 | beta-L-2',3'-dideoxy-3'-thiacytidine monophosphate | Dictyostelium sp. | pH 7.4, 37°C | 645162 |
| 2.7.4.14:km:p58 | 0.2 | CMP | Dictyostelium sp. | pH 7.4, 37°C | 645162 |
| 2.7.4.14:km:p127 | 0.2 | UMP | Dictyostelium sp. | pH 7.4, 37°C | 645162 |
| 2.7.4.14:kcat:p5 | 10 | beta-L-2',3'-dideoxy-3'-thiacytidine monophosphate | Dictyostelium sp. | pH 7.4, 37°C | 645162 |
| 2.7.4.14:kcat:p13 | 410 | CMP | Dictyostelium sp. | pH 7.4, 37°C | 645162 |
| 2.7.4.14:kcat:p18 | 22 | dCMP | Dictyostelium sp. | pH 7.4, 37°C | 645162 |
| 2.7.4.14:kcat:p29 | 217 | UMP | Dictyostelium sp. | pH 7.4, 37°C | 645162 |
| 2.7.1.82:km:p5 | 0.5 | ATP | Achromobacter sp. |  | 137599 |
| 2.7.1.82:km:p21 | 0.4757 | ethanolamine | Plasmodium falciparum 3D7 |  | 702145 |
| 2.7.1.82:ki:p0 | 0.73 | 3,3'-dodecane-1,12-diylbis[5-(2-hydroxyethyl)-4-methyl-1,3-thiazol-3-ium] | Plasmodium falciparum 3D7 |  | 702145 |
| 3.1.26.3:km:p2 | 0.4 | poly(IC) | Salmonella enterica subsp. enterica serovar Typhimurium |  | 134350 |
| 6.1.1.16:km:p13 | 10 | 2-aminobutyric acid | Vigna radiata var. radiata | ATP-diphosphate exchange | 187, 190 |
| 6.1.1.16:km:p33 | 1.15 | ATP | Vigna radiata var. radiata | ATP-diphosphate exchanhge | 190 |
| 6.1.1.16:km:p41 | 0.062 | Cys | Vigna radiata var. radiata | ATP-diphosphate exchange | 187, 190 |
| 6.1.1.16:km:p74 | 0.05 | selenocysteine | Vigna radiata var. radiata | ATP-diphosphate exchange | 187, 190 |
| 6.1.1.16:km:p86 | 0.0012 | tRNACys | Halobacterium sp. | pH 7.5, 40°C, recombinant mutant D417A/E420A | 672180 |
| 6.1.1.16:km:p87 | 0.0013 | tRNACys | Halobacterium sp. | pH 7.5, 40°C, recombinant wild-type enzyme | 672180 |
| 6.1.1.16:km:p89 | 0.0017 | tRNACys | Halobacterium sp. | pH 7.5, 40°C, recombinant mutant D239A/D240A | 672180 |
| 6.1.1.16:km:p90 | 0.0023 | tRNACys | Halobacterium sp. | pH 7.5, 40°C, recombinant mutant D435A/D436A | 672180 |
| 6.1.1.16:kcat:p45 | 0.014 | tRNACys | Halobacterium sp. | pH 7.5, 40°C, recombinant mutant D417A/E420A | 672180 |
| 6.1.1.16:kcat:p47 | 0.03 | tRNACys | Halobacterium sp. | pH 7.5, 40°C, recombinant mutant D435A/D436A | 672180 |
| 6.1.1.16:kcat:p49 | 0.06 | tRNACys | Halobacterium sp. | pH 7.5, 40°C, recombinant mutant D239A/D240A | 672180 |
| 6.1.1.16:kcat:p53 | 0.11 | tRNACys | Halobacterium sp. | pH 7.5, 40°C, recombinant wild-type enzyme | 672180 |
| 6.1.1.16:kcat:p68 | 3 - 6 | tRNACys | Escherichia coli | pH 7.0, 37°C | 652821 |
| 1.1.1.122:km:p3 | 2.6 | L-fucose | Acinetobacter sp. | at pH 8.0 and 37°C | 741316 |
| 1.1.1.122:km:p33 | 2.7 | NAD+ | Acinetobacter sp. | at pH 8.0 and 37°C | 741316 |
| 1.1.1.122:km:p36 | 1.7 | NADP+ | Acinetobacter sp. | at pH 8.0 and 37°C | 741316 |
| 7.2.2.13:kcat:p4 | 25.5 | Na+/in | Pareledone sp. | maximum turnover rate per pump, pH not specified in the publication, 22°C | 720122 |
| 7.1.2.1:km:p41 | 1 - 1.8 | ATP | Schizosaccharomyces pombe |  | 246938 |
| 1.1.99.29:kcat:p66 | 3 - 6 | D-glucose | Macropsalliota meleagris | mutant enzyme N75G/N175Q, at pH 7.5 and 30°C | 740401 |
| 3.2.1.54:km:p12 | 1.23 | alpha-cyclodextrin | Bacillus sp. (in: firmicutes) |  | 136627 |
| 3.2.1.54:km:p20 | 4.1 | alpha-cyclodextrin | Flavobacterium sp. 92 | wild-type | 699568 |
| 3.2.1.54:km:p21 | 4.4 | alpha-cyclodextrin | unidentified |  | 679897 |
| 3.2.1.54:km:p22 | 5 | alpha-cyclodextrin | Paenibacillus sp. |  | 665437 |
| 3.2.1.54:km:p23 | 5.66 | alpha-cyclodextrin | Paenibacillus sp. | pH 7.0, 40°C | 664779 |
| 3.2.1.54:km:p27 | 0.244 | beta-cyclodextrin | Flavobacterium sp. |  | 136619 |
| 3.2.1.54:km:p29 | 0.454 | beta-cyclodextrin | Bacillus sp. (in: firmicutes) | pH 7.0 | 664906 |
| 3.2.1.54:km:p32 | 0.83 | beta-cyclodextrin | Bacillus sp. (in: firmicutes) |  | 136627 |
| 3.2.1.54:km:p33 | 0.889 | beta-cyclodextrin | Bacillus sp. (in: firmicutes) | pH 6.0 | 664906 |
| 3.2.1.54:km:p41 | 2.47 | beta-cyclodextrin | Paenibacillus sp. | pH 7.0, 40°C | 664779 |
| 3.2.1.54:km:p42 | 2.5 | beta-cyclodextrin | Paenibacillus sp. |  | 665437 |
| 3.2.1.54:km:p45 | 2.9 | beta-cyclodextrin | Flavobacterium sp. 92 | wild-type | 699568 |
| 3.2.1.54:km:p53 | 6.1 | beta-cyclodextrin | unidentified |  | 679897 |
| 3.2.1.54:km:p57 | 1.43 | beta-cyclomaltodextrin | Bacillus sp. (in: firmicutes) | pH 6.0, dimer | 646803 |
| 3.2.1.54:km:p58 | 8.68 | beta-cyclomaltodextrin | Bacillus sp. (in: firmicutes) | pH 7.0, dodecamer | 646803 |
| 3.2.1.54:km:p64 | 0.92 | gamma-cyclodextrin | Bacillus sp. (in: firmicutes) |  | 136627 |
| 3.2.1.54:km:p67 | 2.2 | gamma-cyclodextrin | Flavobacterium sp. 92 | wild-type | 699568 |
| 3.2.1.54:km:p69 | 2.9 | gamma-cyclodextrin | Paenibacillus sp. |  | 665437 |
| 3.2.1.54:km:p70 | 3.1 | gamma-cyclodextrin | Paenibacillus sp. | pH 7.0, 40°C | 664779 |
| 3.2.1.54:km:p101 | 2.11 | pullulan | Bacillus sp. (in: firmicutes) |  | 136627 |
| 3.2.1.54:km:p103 | 3.01 | soluble starch | Bacillus sp. (in: firmicutes) |  | 136627 |
| 3.2.1.54:kcat:p4 | 25 | alpha-cyclodextrin | Paenibacillus sp. |  | 665437 |
| 3.2.1.54:kcat:p5 | 40.9 | alpha-cyclodextrin | Flavobacterium sp. 92 | wild-type | 699568 |
| 3.2.1.54:kcat:p11 | 483 | alpha-cyclodextrin | Anoxybacillus flavithermus subsp. flavithermus | pH 7.0, 65°C, mutant enzyme H403R | 770841 |
| 3.2.1.54:kcat:p14 | 580 | alpha-cyclodextrin | Anoxybacillus flavithermus subsp. flavithermus | pH 7.0, 65°C, wild-type enzyme | 770841 |
| 3.2.1.54:kcat:p16 | 580 | alpha-cyclodextrin | Anoxybacillus flavithermus subsp. flavithermus | pH 7.0, 65°C | 776028 |
| 3.2.1.54:kcat:p17 | 800 | alpha-cyclodextrin | Paenibacillus sp. | pH 7.0, 40°C | 664779 |
| 3.2.1.54:kcat:p19 | 0.19 | amylopectin | Bacillus sp. (in: firmicutes) |  | 665284 |
| 3.2.1.54:kcat:p20 | 50.36 | amylopectin | Bacillus sp. (in: firmicutes) |  | 665284 |
| 3.2.1.54:kcat:p21 | 2 - 8 | amylose | Bacillus sp. (in: firmicutes) |  | 665284 |
| 3.2.1.54:kcat:p23 | 22.11 | amylose | Bacillus sp. (in: firmicutes) |  | 665284 |
| 3.2.1.54:kcat:p27 | 3 | beta-cyclodextrin | Bacillus sp. (in: firmicutes) | pH 7.0 | 664906 |
| 3.2.1.54:kcat:p28 | 8.5 | beta-cyclodextrin | Bacillus sp. (in: firmicutes) | pH 6.0 | 664906 |
| 3.2.1.54:kcat:p30 | 26.5 | beta-cyclodextrin | Flavobacterium sp. 92 | wild-type | 699568 |
| 3.2.1.54:kcat:p31 | 36.7 | beta-cyclodextrin | Paenibacillus sp. |  | 665437 |
| 3.2.1.54:kcat:p34 | 78.2 | beta-cyclodextrin | Bacillus sp. (in: firmicutes) | pH 7.0 | 664906 |
| 3.2.1.54:kcat:p44 | 382 | beta-cyclodextrin | Anoxybacillus flavithermus subsp. flavithermus | pH 7.0, 65°C, wild-type enzyme | 770841 |
| 3.2.1.54:kcat:p46 | 382 | beta-cyclodextrin | Anoxybacillus flavithermus subsp. flavithermus | pH 7.0, 65°C | 776028 |
| 3.2.1.54:kcat:p47 | 447 | beta-cyclodextrin | Anoxybacillus flavithermus subsp. flavithermus | pH 7.0, 65°C, mutant enzyme H403R | 770841 |
| 3.2.1.54:kcat:p50 | 2044 | beta-cyclodextrin | Paenibacillus sp. | pH 7.0, 40°C | 664779 |
| 3.2.1.54:kcat:p51 | 0.7 | beta-cyclomaltodextrin | Bacillus sp. (in: firmicutes) | pH 7.0, dodecamer | 646803 |
| 3.2.1.54:kcat:p52 | 1.68 | beta-cyclomaltodextrin | Bacillus sp. (in: firmicutes) | pH 6.0, dimer | 646803 |
| 3.2.1.54:kcat:p53 | 3 | cyclomaltoheptaose | Bacillus sp. (in: firmicutes) |  | 665284 |
| 3.2.1.54:kcat:p54 | 78.18 | cyclomaltoheptaose | Bacillus sp. (in: firmicutes) |  | 665284 |
| 3.2.1.54:kcat:p56 | 17.4 | gamma-cyclodextrin | Flavobacterium sp. 92 | wild-type | 699568 |
| 3.2.1.54:kcat:p57 | 26.7 | gamma-cyclodextrin | Paenibacillus sp. |  | 665437 |
| 3.2.1.54:kcat:p63 | 308 | gamma-cyclodextrin | Anoxybacillus flavithermus subsp. flavithermus | pH 7.0, 65°C, wild-type enzyme | 770841 |
| 3.2.1.54:kcat:p65 | 308 | gamma-cyclodextrin | Anoxybacillus flavithermus subsp. flavithermus | pH 7.0, 65°C | 776028 |
| 3.2.1.54:kcat:p66 | 414 | gamma-cyclodextrin | Anoxybacillus flavithermus subsp. flavithermus | pH 7.0, 65°C, mutant enzyme H403R | 770841 |
| 3.2.1.54:kcat:p68 | 1155 | gamma-cyclodextrin | Paenibacillus sp. | pH 7.0, 40°C | 664779 |

BRENDA data are CC BY 4.0 (Chang et al. 2021, Nucleic Acids Res. 49:D498).
