# Source of the numbers in main.tex

Written by `paper/manuscript/make_numbers.py`; do not edit by hand. Paths are relative to the repository root.
`annotators/A` is label run A (provisional, not adjudicated). Percentages are rounded to one decimal.

**Every cluster-bootstrap, BCa and leave-one-enzyme-out figure comes from `paper/results/heldout_followup.json`** (`paper/heldout/followup_analyses.py`, 10,000 draws). `heldout_summary.json` has intervals for the same quantities from another set of draws, which differ by a few tenths of a point; the manuscript does not quote them.

## Checked by the script

Each value was read from the file and found in main.tex.

| Where | Number | File | Key |
|---|---|---|---|
| Table 3, textbf{Attribution error}, of answers | 174/382; 43/382; 16/376; 4/364; 17/368 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/error (* = B1, B2, B3, B5, C) |
| Table 3, percent | 45.5; 11.3; 4.3; 1.1; 4.6 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/error/percent (* = B1, B2, B3, B5, C) |
| Table 3, Wilson 95% | 40.6 to 50.6; 8.5 to 14.8; 2.6 to 6.8; 0.4 to 2.8; 2.9 to 7.3 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/error/wilson_95 (* = B1, B2, B3, B5, C) |
| Table 3, cluster 95% | 38.1 to 53.0; 6.9 to 16.3; 1.9 to 6.9; 0.3 to 2.3; 1.9 to 7.9 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/error/cluster_bootstrap_95 (* = B1, B2, B3, B5, C) |
| Table 3, Enzymes with an error, of 39 | 35; 18; 10; 4; 9 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/error/enzymes_with_one (* = B1, B2, B3, B5, C) |
| Table 3, Coverage, of queries with a usable row | 198/354; 325/354; 346/354; 346/354; 344/354 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/coverage (* = B1, B2, B3, B5, C) |
| Table 3, percent | 55.9; 91.8; 97.7; 97.7; 97.2 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/coverage/percent (* = B1, B2, B3, B5, C) |
| Table 3, cluster 95% | 48.1 to 63.7; 87.1 to 95.7; 95.8 to 99.4; 95.8 to 99.4; 94.8 to 98.9 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/coverage/cluster_bootstrap_95 (* = B1, B2, B3, B5, C) |
| Table 3, Refused, of 382 | 0; 0; 6; 18; 14 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/refused (* = B1, B2, B3, B5, C) |
| Table 3, False refusals | 0; 0; 2; 3; 2 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/false_refusals (* = B1, B2, B3, B5, C) |
| Table 3; Figure 3, Wrong organism | 126; 0; 0; 0; 0 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/classes/wrong_organism (* = B1, B2, B3, B5, C) |
| Table 3; Figure 3, Wrong compound | 40; 0; 0; 0; 1 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/classes/wrong_compound (* = B1, B2, B3, B5, C) |
| Table 3; Figure 3, Protein variant, not merely tagged | 43; 33; 2; 1; 2 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/classes/variant (* = B1, B2, B3, B5, C) |
| Table 3; Figure 3, Tagged or fused protein | 11; 7; 11; 0; 11 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/classes/tagged (* = B1, B2, B3, B5, C) |
| Table 3; Figure 3, Altered preparation or assay | 2; 3; 3; 3; 4 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/classes/altered (* = B1, B2, B3, B5, C) |
| Table 3; Figure 3, Isozyme-specific (not an error) | 12; 11; 11; 11; 3 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/classes/isozyme (* = B1, B2, B3, B5, C) |
| Table S2, Tagged rows not errors | 168/382; 36/382; 5/376; 4/364; 7/368 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/error_without_tagged (* = B1, B2, B3, B5, C) |
| Table S2, percent | 44.0; 9.4; 1.3; 1.1; 1.9 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/error_without_tagged/percent (* = B1, B2, B3, B5, C) |
| Table S2, cluster 95% | 36.5 to 51.6; 5.6 to 14.2; 0.3 to 2.6; 0.3 to 2.3; 0.5 to 4.1 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/error_without_tagged/cluster_bootstrap_95 (* = B1, B2, B3, B5, C) |
| Table S2, Isozyme-specific rows errors | 182/382; 54/382; 27/376; 15/364; 20/368 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/error_with_isozyme (* = B1, B2, B3, B5, C) |
| Table S2, percent | 47.6; 14.1; 7.2; 4.1; 5.4 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/error_with_isozyme/percent (* = B1, B2, B3, B5, C) |
| Table S2, cluster 95% | 40.1 to 55.1; 9.6 to 19.3; 4.3 to 10.3; 1.9 to 6.6; 2.7 to 8.7 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/error_with_isozyme/cluster_bootstrap_95 (* = B1, B2, B3, B5, C) |
| Table S2, Unsure labels errors | 176/382; 46/382; 19/376; 7/364; 21/368 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/error_with_unsure (* = B1, B2, B3, B5, C) |
| Table S2, percent | 46.1; 12.0; 5.1; 1.9; 5.7 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/error_with_unsure/percent (* = B1, B2, B3, B5, C) |
| Table S2, cluster 95% | 38.7 to 53.3; 7.7 to 16.9; 2.7 to 7.6; 0.8 to 3.3; 3.0 to 8.9 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/error_with_unsure/cluster_bootstrap_95 (* = B1, B2, B3, B5, C) |
| Table S2, Any label but usable an error | 184/382; 57/382; 30/376; 18/364; 24/368 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/protocol_formula_any_non_usable (* = B1, B2, B3, B5, C) |
| Table S2, percent | 48.2; 14.9; 8.0; 4.9; 6.5 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/protocol_formula_any_non_usable/percent (* = B1, B2, B3, B5, C) |
| Table S2, cluster 95% | 40.6 to 55.6; 10.3 to 20.2; 4.9 to 11.3; 2.4 to 7.9; 3.8 to 9.6 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/protocol_formula_any_non_usable/cluster_bootstrap_95 (* = B1, B2, B3, B5, C) |
| Table S2, Coverage, isozyme rows usable | 206/364; 336/364; 357/364; 357/364; 347/364 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/coverage_isozyme_usable (* = B1, B2, B3, B5, C) |
| Table S2, percent | 56.6; 92.3; 98.1; 98.1; 95.3 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/coverage_isozyme_usable/percent (* = B1, B2, B3, B5, C) |
| Table S2, cluster 95% | 49.0 to 64.1; 87.7 to 96.1; 96.2 to 99.5; 96.2 to 99.5; 92.3 to 97.8 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/coverage_isozyme_usable/cluster_bootstrap_95 (* = B1, B2, B3, B5, C) |
| Table S2, False refusals, isozyme rows usable | 0; 0; 2; 3; 9 | `paper/results/heldout_followup.json` | annotators/A/answerable/policies/*/false_refusals_isozyme_usable (* = B1, B2, B3, B5, C) |
| Table S2, several rows, Attribution error | 73/112; 38/112; 15/112; 4/102; 16/105 | `paper/results/heldout_followup.json` | annotators/A/several_rows/policies/*/error (* = B1, B2, B3, B5, C) |
| Table S2, several rows, percent | 65.2; 33.9; 13.4; 3.9; 15.2 | `paper/results/heldout_followup.json` | annotators/A/several_rows/policies/*/error/percent (* = B1, B2, B3, B5, C) |
| Table S2, several rows, cluster 95% | 55.0 to 74.8; 21.6 to 46.5; 6.2 to 20.9; 0.9 to 7.8; 6.2 to 25.0 | `paper/results/heldout_followup.json` | annotators/A/several_rows/policies/*/error/cluster_bootstrap_95 (* = B1, B2, B3, B5, C) |
| Table S2, several rows, Coverage | 31/94; 65/94; 88/94; 89/94; 86/94 | `paper/results/heldout_followup.json` | annotators/A/several_rows/policies/*/coverage (* = B1, B2, B3, B5, C) |
| Table S2, several rows, percent | 33.0; 69.1; 93.6; 94.7; 91.5 | `paper/results/heldout_followup.json` | annotators/A/several_rows/policies/*/coverage/percent (* = B1, B2, B3, B5, C) |
| Table S2, several rows, cluster 95% | 21.9 to 45.7; 54.5 to 82.6; 87.8 to 98.1; 90.2 to 98.7; 83.8 to 97.6 | `paper/results/heldout_followup.json` | annotators/A/several_rows/policies/*/coverage/cluster_bootstrap_95 (* = B1, B2, B3, B5, C) |
| Table 4, Answered by both | 376; 368; 367 | `paper/results/heldout_followup.json` | annotators/A/answerable/paired/*/both_answered (* = B3 minus B2, C minus B2, C minus B3) |
| Table 4, Both in error | 16; 16; 14 | `paper/results/heldout_followup.json` | annotators/A/answerable/paired/*/both_in_error (* = B3 minus B2, C minus B2, C minus B3) |
| Table 4, Neither in error | 337; 328; 348 | `paper/results/heldout_followup.json` | annotators/A/answerable/paired/*/neither (* = B3 minus B2, C minus B2, C minus B3) |
| Table 4, textbf{Difference in error}, points | -6.1; -6.0; 0.3 | `paper/results/heldout_followup.json` | annotators/A/answerable/paired/*/error_difference/points (* = B3 minus B2, C minus B2, C minus B3) |
| Table 4, cluster bootstrap 95% | -9.9 to -3.0; -9.7 to -2.9; -0.6 to 1.3 | `paper/results/heldout_followup.json` | annotators/A/answerable/paired/*/error_difference/cluster_bootstrap_95 (* = B3 minus B2, C minus B2, C minus B3) |
| Table 4, BCa cluster bootstrap 95% | -10.5 to -3.3; -10.3 to -3.2; -0.6 to 1.3 | `paper/results/heldout_followup.json` | annotators/A/answerable/paired/*/error_difference/bca_95 (* = B3 minus B2, C minus B2, C minus B3) |
| Table 4, range, leaving out one enzyme | -6.4 to -5.2; -6.2 to -5.0; 0.0 to 0.6 | `paper/results/heldout_followup.json` | annotators/A/answerable/paired/*/error_difference/leave_one_enzyme_out_range (* = B3 minus B2, C minus B2, C minus B3) |
| Table 4, Difference in coverage, points | 5.9; 5.4; -0.6 | `paper/results/heldout_followup.json` | annotators/A/answerable/paired/*/coverage_difference/points (* = B3 minus B2, C minus B2, C minus B3) |
| Table 4, cluster bootstrap 95% | 2.5 to 10.0; 2.1 to 9.2; -2.0 to 0.8 | `paper/results/heldout_followup.json` | annotators/A/answerable/paired/*/coverage_difference/cluster_bootstrap_95 (* = B3 minus B2, C minus B2, C minus B3) |
| Table 4, B3 minus B2, only B3 in error | 0 | `paper/results/heldout_followup.json` | annotators/A/answerable/paired/B3 minus B2/only_B3_in_error |
| Table 4, B3 minus B2, only B2 in error | 23 | `paper/results/heldout_followup.json` | annotators/A/answerable/paired/B3 minus B2/only_B2_in_error |
| Table 4, C minus B2, only C in error | 1 | `paper/results/heldout_followup.json` | annotators/A/answerable/paired/C minus B2/only_C_in_error |
| Table 4, C minus B2, only B2 in error | 23 | `paper/results/heldout_followup.json` | annotators/A/answerable/paired/C minus B2/only_B2_in_error |
| Table 4, C minus B3, only C in error | 3 | `paper/results/heldout_followup.json` | annotators/A/answerable/paired/C minus B3/only_C_in_error |
| Table 4, C minus B3, only B3 in error | 2 | `paper/results/heldout_followup.json` | annotators/A/answerable/paired/C minus B3/only_B3_in_error |
| Table 4 | 367 | `paper/results/heldout_followup.json` | annotators/A/answerable/paired/C minus B3/both_answered |
| Conclusion | 0.3 | `paper/results/heldout_followup.json` | annotators/A/answerable/paired/C minus B3/error_difference/points |
| 5.2, several rows | 1.0 | `paper/results/heldout_followup.json` | annotators/A/several_rows/paired/C minus B3/error_difference/points |
| 5.2, several rows | $-2.2$ to 4.2 | `paper/results/heldout_followup.json` | annotators/A/several_rows/paired/C minus B3/error_difference/cluster_bootstrap_95 |
| 5.4, isozyme as error, C minus B3 | 0.0 | `paper/results/heldout_followup.json` | annotators/A/answerable/paired/C minus B3/error_with_isozyme_difference/points |
| 5.2, median ablation | 43 errors in 382 | `paper/results/heldout_followup.json` | annotators/A/ablation_median_row_without_commentary |
| Table S3, B3, Usable row | 325: 323; 0; 2; 0; 0 | `paper/results/heldout_followup.json` | annotators/A/fate_of_B2_answers/B3/usable -> * |
| Table S3, B3, Attribution error | 43: 23; 16; 4; 0; 0 | `paper/results/heldout_followup.json` | annotators/A/fate_of_B2_answers/B3/error -> * |
| Table S3, B3, Isozyme-specific row | 11: 0; 0; 0; 11; 0 | `paper/results/heldout_followup.json` | annotators/A/fate_of_B2_answers/B3/isozyme -> * |
| Table S3, B3, Unsure label | 3: 0; 0; 0; 0; 3 | `paper/results/heldout_followup.json` | annotators/A/fate_of_B2_answers/B3/unsure -> * |
| 5.2, single-row queries, B3 | 4 of B2's 5 errors refused, 2 usable rows refused | `paper/results/heldout_followup.json` | annotators/A/fate_of_B2_answers_single_row/B3 |
| Table S3, C, Usable row | 325: 320; 1; 2; 0; 2 | `paper/results/heldout_followup.json` | annotators/A/fate_of_B2_answers/C/usable -> * |
| Table S3, C, Attribution error | 43: 23; 16; 4; 0; 0 | `paper/results/heldout_followup.json` | annotators/A/fate_of_B2_answers/C/error -> * |
| Table S3, C, Isozyme-specific row | 11: 1; 0; 7; 3; 0 | `paper/results/heldout_followup.json` | annotators/A/fate_of_B2_answers/C/isozyme -> * |
| Table S3, C, Unsure label | 3: 0; 0; 1; 0; 2 | `paper/results/heldout_followup.json` | annotators/A/fate_of_B2_answers/C/unsure -> * |
| 5.2, single-row queries, C | 4 of B2's 5 errors refused, 2 usable rows refused | `paper/results/heldout_followup.json` | annotators/A/fate_of_B2_answers_single_row/C |
| 5.3, errors with a usable row on the page, C | 6 | `paper/results/heldout_followup.json` | annotators/A/errors_with_a_usable_row_on_the_page/C/with |
| 5.3, errors without one, C | 11 | `paper/results/heldout_followup.json` | annotators/A/errors_with_a_usable_row_on_the_page/C/without |
| 5.3, the same split for B3 | 11 and 5 | `paper/results/heldout_followup.json` | annotators/A/errors_with_a_usable_row_on_the_page/B3 |
| 5.3, tagged answers of C | 11 | `paper/results/heldout_followup.json` | annotators/A/C_tagged_answers/all |
| 5.3, without a note | 8 | `paper/results/heldout_followup.json` | annotators/A/C_tagged_answers/without_a_note |
| 5.4, causes of the 14 refusals | 6; 4; 2; 1; 1 | `paper/results/heldout_followup.json`, `heldout_rows.csv` | annotators/A/refusals/C (query and source), read with the rows of each query |
| 5.4, rows below the kcat bound | 10 | `paper/results/heldout_followup.json` | annotators/A/kcat_rows_below_the_floor_not_marked_mutant/rows |
| 5.4, their EC numbers | 4 | `paper/results/heldout_followup.json` | annotators/A/kcat_rows_below_the_floor_not_marked_mutant/ec_numbers |
| 5.5, fold, pairs | 23 | `paper/results/heldout_followup.json` | annotators/A/fold_between_B2_error_and_usable_row_of_C/pairs |
| 5.5, fold, up to 2 | 12 | `paper/results/heldout_followup.json` | annotators/A/fold_between_B2_error_and_usable_row_of_C/up_to_2_fold |
| 5.5, fold, above 300 | 6 | `paper/results/heldout_followup.json` | annotators/A/fold_between_B2_error_and_usable_row_of_C/above_300_fold |
| 5.5, spread, queries | 66 | `paper/results/heldout_followup.json` | annotators/A/spread_among_usable_rows_of_one_query/queries_with_two_or_more |
| 5.5, spread, median | 2.9 | `paper/results/heldout_followup.json` | annotators/A/spread_among_usable_rows_of_one_query/median_fold |
| 5.5, spread, above 100 | 7 | `paper/results/heldout_followup.json` | annotators/A/spread_among_usable_rows_of_one_query/above_100_fold |
| 4, rows labelled variant | 280 | `paper/results/heldout_followup.json` | annotators/A/what_the_labels_rest_on/rows_labelled_variant |
| 4, matching B3's words | 273 | `paper/results/heldout_followup.json` | annotators/A/what_the_labels_rest_on/of_them_matching_B3_words |
| 4, usable, no commentary | 89 | `paper/results/heldout_followup.json` | annotators/A/what_the_labels_rest_on/of_them_empty_commentary |
| 4, usable, wild or native | 43 | `paper/results/heldout_followup.json` | annotators/A/what_the_labels_rest_on/of_them_saying_wild_type_or_native |
| 7, several accessions | 27 | `paper/results/heldout_followup.json` | annotators/A/what_the_labels_rest_on/of_them_several_uniprot_accessions_for_that_EC_and_organism |
| 5.5, page rule, B2 | 46 of 386 | `paper/results/heldout_followup.json` | annotators/A/page_rule_queries/error/B2 |
| 5.5, page rule, B2, percent and interval | 11.9\%, 7.3 to 17.1 | `paper/results/heldout_followup.json` | annotators/A/page_rule_queries/error/B2 |
| 5.5, page rule, B3 | 18 of 381 | `paper/results/heldout_followup.json` | annotators/A/page_rule_queries/error/B3 |
| 5.5, page rule, B3, percent and interval | 4.7\%, 2.4 to 7.3 | `paper/results/heldout_followup.json` | annotators/A/page_rule_queries/error/B3 |
| 5.5, page rule, C | 19 of 371 | `paper/results/heldout_followup.json` | annotators/A/page_rule_queries/error/C |
| 5.5, page rule, C, percent and interval | 5.1\%, 2.4 to 8.5 | `paper/results/heldout_followup.json` | annotators/A/page_rule_queries/error/C |
| 5.5, page rule, C minus B3 | 0.3 | `paper/results/heldout_followup.json` | annotators/A/page_rule_queries/C minus B3/points |
| 5.5, the 23 queries alone, run A, B2; B3; C | 3; 2; 2 | `paper/results/heldout_followup.json` | annotators/A/supplement/error |
| 5.5, the 23 queries alone, run B, B2; B3; C | 2; 1; 0 | `paper/results/heldout_followup.json` | annotators/B/supplement/error |
| 5.1, run B gives the same error counts | checked for B1, B2, B3, B5, C | `paper/results/heldout_followup.json` | annotators/B/answerable/policies/*/error |
| S2, by quantity, Km, B2 | 19/185 | `paper/results/heldout_followup.json` | annotators/A/errors_by_quantity/km/B2 |
| S2, by quantity, Km, B3 | 7/181 | `paper/results/heldout_followup.json` | annotators/A/errors_by_quantity/km/B3 |
| S2, by quantity, Km, C | 8/180 | `paper/results/heldout_followup.json` | annotators/A/errors_by_quantity/km/C |
| S2, by quantity, kcat, B2 | 21/127 | `paper/results/heldout_followup.json` | annotators/A/errors_by_quantity/kcat/B2 |
| S2, by quantity, kcat, B3 | 7/125 | `paper/results/heldout_followup.json` | annotators/A/errors_by_quantity/kcat/B3 |
| S2, by quantity, kcat, C | 7/119 | `paper/results/heldout_followup.json` | annotators/A/errors_by_quantity/kcat/C |
| S2, by quantity, Ki, B2 | 3/70 | `paper/results/heldout_followup.json` | annotators/A/errors_by_quantity/ki/B2 |
| S2, by quantity, Ki, B3 | 2/70 | `paper/results/heldout_followup.json` | annotators/A/errors_by_quantity/ki/B3 |
| S2, by quantity, Ki, C | 2/69 | `paper/results/heldout_followup.json` | annotators/A/errors_by_quantity/ki/C |
| S2, four enzymes with most errors, C | 11 | `paper/results/heldout_followup.json` | annotators/A/errors_in_the_4_enzymes_with_most/C |
| Figure S1, enzymes not shown | 17 | `paper/results/heldout_followup.json` | annotators/A/enzymes_without_error/and_without_refusal |
| 4, ascending order on the page | 112 | `paper/results/heldout_followup.json` | page_order/first_row_has_the_lowest_value |
| S1, reason given | 368 | `paper/results/heldout_followup.json` | C_reason_given/answers |
| S1, reason given | 299 | `paper/results/heldout_followup.json` | C_reason_given/only_row_remaining |
| S1, reason given | 45 | `paper/results/heldout_followup.json` | C_reason_given/lower_of_two_middle |
| S1, reason given | 15 | `paper/results/heldout_followup.json` | C_reason_given/median_of_odd_number |
| S1, reason given | 9 | `paper/results/heldout_followup.json` | C_reason_given/nearest_pH_7.4_of_two_middle |
| S1, reason given | 6 | `paper/results/heldout_followup.json` | C_reason_given/control_over_treated_arm |
| S1, reason given | 3 | `paper/results/heldout_followup.json` | C_reason_given/native_source_over_recombinant |
| 4, resamples | 10\,000 | `paper/results/heldout_followup.json` | draws |
| 4, queries in all | 473 | `paper/results/heldout_summary.json` | input_checks/queries |
| 4, labelling tasks | 1044 | `paper/results/heldout_summary.json` | input_checks/tasks_in_index |
| 5.5, unanswerable, B2 | 0/91 | `paper/results/heldout_summary.json` | unanswerable/by_policy/B2/returned_a_value |
| 5.5, repeatability | 1041 of 1044 | `paper/results/heldout_summary.json` | agreement/A vs B/all_three_fields_equal |
| S2, tool labels, B1 | 171/382 | `paper/results/heldout_summary.json` | results/tool/answerable queries/B1/of_answered/protocol_error |
| S2, tool labels, B2 | 40/382 | `paper/results/heldout_summary.json` | results/tool/answerable queries/B2/of_answered/protocol_error |
| S2, tool labels, C | 9/368 | `paper/results/heldout_summary.json` | results/tool/answerable queries/C/of_answered/protocol_error |
| 5.5; Table S4, row 3 | 3363 | `paper/results/heldout_page_enumeration.json` | counts/page_rows_with_value |
| 5.5; Table S4, row 3 | 172 | `paper/results/heldout_page_enumeration.json` | counts/not_yielded_with_value |
| 5.5; Table S4, row 3 | 25 | `paper/results/heldout_page_enumeration.json` | counts/rows_with_organism_or_compound_misread |
| 5.5; Table S4, row 3 | 386 | `paper/results/heldout_page_enumeration.json` | counts/page_rule_answerable |
| 5.5; Table S4, row 3 | 23 | `paper/results/heldout_page_enumeration.json` | counts/page_rule_answerable_never_asked |
| 5.5; Table S4, row 3 | 19 | `paper/results/heldout_page_enumeration.json` | counts/asked_answerable_not_page_rule |
| 5.5; Table S4, row 3 | 91 | `paper/results/heldout_page_enumeration.json` | counts/asked_unanswerable |
| Table S4, row 5 | 291 | `paper/results/heldout_run_meta.json` | network/not_sent_host_refuses_this_address |
| Table S4, row 5 | 45 | `paper/results/heldout_run_meta.json` | queries_with_a_failed_request_by_host/pubchem.ncbi.nlm.nih.gov |
| S3, development set, B | 24 of 413 | `paper/results/devset_summary.json` | overall/b2/of_answered/primary_error |
| S3, development set, C | 1 of 392 | `paper/results/devset_summary.json` | overall/c/of_answered/primary_error |
| S3, refusals | 21 | `paper/results/devset_summary.json` | overall/c/refused |
| S3, false refusals | 8 | `paper/results/devset_summary.json` | overall/c/with_usable_row/refused_lost_coverage |
| Table 2, cross_species_withheld | 91 | `paper/results/heldout_queries.csv` | lines with policy C, status refused, by c_source |
| Table 2, variant_withheld | 11 | `paper/results/heldout_queries.csv` | lines with policy C, status refused, by c_source |
| Table 2, implausible_withheld | 2 | `paper/results/heldout_queries.csv` | lines with policy C, status refused, by c_source |
| Table 2, not_found | 1 | `paper/results/heldout_queries.csv` | lines with policy C, status refused, by c_source |
| Second sample | Answered & 800 & 783 & 774 & 786  | `paper/heldout2/summary.json` | analyses/primary: annotator A/policies/*/answered |
| Second sample | textbf{Wrong} & 117 & 30 & 19 & 40  | `paper/heldout2/summary.json` | analyses/primary: annotator A/policies/*/wrong |
| Second sample | quad percent & 14.62 & 3.75 & 2.38 & 5.00  | `paper/heldout2/summary.json` | analyses/primary: annotator A/policies/*/wrong_per_query |
| Second sample | quad cluster 95% & 10.63--19.07 & 1.93--5.94 & 0.89--4.41 & 2.36--8.37  | `paper/heldout2/summary.json` | analyses/primary: annotator A/policies/*/wrong_per_query_95 |
| Second sample | Usable, percent & 81.25 & 89.62 & 89.75 & 89.50  | `paper/heldout2/summary.json` | analyses/primary: annotator A/policies/*/usable_per_query |
| Second sample | -9.62 & textbf{1.25} & 2.62 & | `paper/heldout2/summary.json` | analyses/primary: annotator A/C_minus_*/wrong_per_query |
| Second sample | -12.81 to -6.70 & -0.51 to 4.15 & 0.51 to 5.70 & | `paper/heldout2/summary.json` | analyses/primary: annotator A/C_minus_*/wrong_per_query_95 |
| Second sample | 8.25 & -0.12 & -0.25 & | `paper/heldout2/summary.json` | analyses/primary: annotator A/C_minus_*/usable_per_query |
| Second sample | 5.47 to 11.31 & -1.02 to 0.75 & -1.12 to 0.61 & | `paper/heldout2/summary.json` | analyses/primary: annotator A/C_minus_*/usable_per_query_95 |
| Second sample | -8.52 & 0.00 & 0.26 & | `paper/heldout2/summary.json` | analyses/primary: annotator A/C_minus_*/wrong_both_answered |
| Second sample | -11.60 to -5.78 & -0.72 to 0.74 & -0.38 to 0.92 & | `paper/heldout2/summary.json` | analyses/primary: annotator A/C_minus_*/wrong_both_answered_95 |
| Second sample | were 19 altered assays or preparations, 17 variants and 4 tagged | `paper/heldout2/summary.json` | error_classes_annotator_A/C |
| Second sample | B3's 30 were 17, 9 and 4 | `paper/heldout2/summary.json` | error_classes_annotator_A/B3 |
| Second sample | On the 191 unanswerable queries no policy | `paper/heldout2/summary.json` | unanswerable |
| Second sample | +2.62 | `paper/heldout2/summary.json` | analyses/primary: annotator A/C_minus_B5/wrong_per_query (abstract) |
| Second sample | 0.51 to 5.70 | `paper/heldout2/summary.json` | analyses/primary: annotator A/C_minus_B5/wrong_per_query_95 (abstract) |
| Second sample | the counts were 40 and 34 (+0.75, -0.37 to 2.32) | `paper/heldout2/summary.json` | analyses/annotator B |
| Second sample | it had 25 and B3 30 (-0.62 points, -3.43 to 2.71) | `paper/heldout2/summary.json` | undisclosed_errors/annotator A |
| Second sample | and B5 19 (+0.75, -1.90 to 4.00) | `paper/heldout2/summary.json` | undisclosed_errors/annotator A |
| Second sample | the counts are 36 and 30 | `paper/heldout2/posthoc.json` | annotator_B_nine_slips_corrected |
| Second sample | in the second from 43, 17 and 16, and 11 under B5 | `paper/heldout2/posthoc.json` | enzymes_with_an_error |
| Second sample | on 36.3% of the 267 with several | `paper/heldout2/summary.json` | analyses/A, queries with several matching rows |
| Second sample | of Caterva's 40 errors B5 refused on 19, was wrong too on 17, and gave a row that was not wrong on 4 | `paper/heldout2/posthoc.json` | C_errors |
| Second sample | in 15 of the 40 | `paper/heldout2/posthoc.json` | C_errors/with_a_disclosing_note |
| Second sample | 30 of 788 each; difference 0.00, -0.72 to 0.70 | `paper/heldout2/posthoc.json` | without_that_enzyme/C_minus_B3 |
| Second sample | (1.40, 0.35 to 2.62) | `paper/heldout2/posthoc.json` | without_that_enzyme/C_minus_B5 |
| Third sample | Answered & 791 & 778 & 774 & 765 & 769 & 789  | `paper/heldout3/summary.json` | analyses/primary: annotator A/policies/*/answered |
| Third sample | textbf{Wrong} & 104 & 23 & 16 & 15 & 19 & 32  | `paper/heldout3/summary.json` | analyses/primary: annotator A/policies/*/wrong |
| Third sample | quad percent & 13.15 & 2.91 & 2.02 & 1.90 & 2.40 & 4.05  | `paper/heldout3/summary.json` | analyses/primary: annotator A/policies/*/wrong_per_query |
| Third sample | quad cluster 95% & 9.46--17.15 & 1.11--5.20 & 0.38--4.23 & 0.28--4.48 & 0.62--5.03 & 1.96--6.85  | `paper/heldout3/summary.json` | analyses/primary: annotator A/policies/*/wrong_per_query_95 |
| Third sample | Usable, percent & 84.45 & 92.79 & 93.17 & 93.55 & 93.55 & 93.30  | `paper/heldout3/summary.json` | analyses/primary: annotator A/policies/*/usable_per_query |
| Third sample | Enzymes with an error, of 80 & 41 & 11 & 6 & 6 & 8 & 16  | `paper/heldout3/summary.json` | analyses/primary: annotator A/policies/*/enzymes_with_an_error |
| Third sample | -11.25 & -1.01 & -0.13 & & textbf{-0.51} & -2.15 | `paper/heldout3/summary.json` | analyses/primary: annotator A/C_minus_*/wrong_per_query |
| Third sample | -14.99 to -7.77 & -2.25 to 0.25 & -1.28 to 1.02 & & textbf{-1.19 to 0.00} & -3.58 to -0.99 | `paper/heldout3/summary.json` | analyses/primary: annotator A/C_minus_*/wrong_per_query_95 |
| Third sample | 9.10 & 0.76 & 0.38 & & 0.00 & 0.25 | `paper/heldout3/summary.json` | analyses/primary: annotator A/C_minus_*/usable_per_query |
| Third sample | 5.76 to 12.52 & -0.75 to 2.22 & -1.06 to 1.77 & & 0.00 to 0.00 & 0.00 to 0.78 | `paper/heldout3/summary.json` | analyses/primary: annotator A/C_minus_*/usable_per_query_95 |
| Third sample | -9.54 & -0.52 & -0.13 & & 0.00 & 0.00 | `paper/heldout3/summary.json` | analyses/primary: annotator A/C_minus_*/wrong_both_answered |
| Third sample | -13.08 to -6.21 & -1.79 to 0.72 & -1.32 to 1.05 & & 0.00 to 0.00 & 0.00 to 0.00 | `paper/heldout3/summary.json` | analyses/primary: annotator A/C_minus_*/wrong_both_answered_95 |
| Third sample | The rule withheld 4 of 791 answers. C+ returned all four, and the annotator called all four tagged | `paper/heldout3/summary.json` | altered_withheld |
| Third sample | the difference is -0.51 points of wrong answers per query (-1.19 to 0.00) with usable answers unchanged, 0.00 (0.00 to 0.00) | `paper/heldout3/summary.json` | analyses/primary: annotator A/C_minus_C+ |
| Third sample | Annotator B gives the same 15 and 19 | `paper/heldout3/summary.json` | analyses/annotator B |
| Third sample | number 15 either way, a difference of 0.00 points (0.00 to 0.00) | `paper/heldout3/summary.json` | undisclosed_errors/annotator A/C_minus_C+ |
| Third sample | C and C+ are wrong on 15 queries each and C+ answers 0.51 points more usefully (-1.19 to 0.00 for C minus C+ on usable answers) | `paper/heldout3/summary.json` | analyses/A, tagged counted as usable/C_minus_C+ |
| Third sample | Of C's 15 remaining errors, 13 are rows the annotator calls altered, 1 a variant and 1 a wrong compound | `paper/heldout3/summary.json` | error_classes_annotator_A/C |
| Third sample | in 5.13% of the 10,000 resamples no enzyme carrying one of the four is drawn | `paper/heldout3/summary.json` | primary_reading/resamples_exactly_zero |
| Third sample | the result is ``no difference shown'' | `paper/heldout3/summary.json` | primary_reading/reading |
| Third sample | The four queries lie in 3 of the 80 enzymes (EC 2.5.1.34, 3.4.24.15 and 3.5.1.25) | `paper/heldout3/summary.json` | primary_reading/clustering/which_enzymes |
| Third sample | 4.7% for 3 of 80 | `paper/heldout3/summary.json` | primary_reading/clustering |
| Third sample | C+ minus C++ is -1.64 points (-2.96 to -0.61) | `paper/heldout3/summary.json` | analyses/primary: annotator A/C+_minus_C++/wrong_per_query |
| Third sample | all 17 queries where C and C++ differ are C refusals, and on the 765 both answered they return the same row 763 times | `paper/heldout3/summary.json` | same_row_where_both_answered/C++ |
| Third sample | the same row on 765 of 765 | `paper/heldout3/summary.json` | same_row_where_both_answered/C+ |
| Third sample | the two arms return different rows on 87 of the 764 both answered | `paper/heldout3/summary.json` | same_row_where_both_answered/B5 |
| Third sample | Undisclosed errors are 15 either way | `paper/heldout3/summary.json` | undisclosed_errors/annotator A/C++ |
| Third sample | from 41, 11 and 6, and 6 under B5, with 8 of Caterva's 15 errors on one EC number, 1.14.15.6 | `paper/heldout3/summary.json` | analyses/primary: annotator A/policies/C/errors_on_the_worst_enzyme |
| Third sample | the rule withheld 4 answers that were wrong and cost no coverage at all | `paper/heldout3/summary.json` | altered_withheld |
| Third sample | here the difference is -0.13 points (-1.28 to 1.02), and -1.01 (-2.25 to 0.25) against B3 | `paper/heldout3/summary.json` | analyses/primary: annotator A/C_minus_B3, C_minus_B5 |
| Third sample | B2 was wrong on 13.15% of queries and on 36.0% of the 261 with several matching rows | `paper/heldout3/summary.json` | analyses/A, queries with several matching rows |
| Third sample | C++, which also admits laboratory mutants, was wrong on 32 queries, 2.15 points more than C (-3.58 to -0.99 for C minus it) | `paper/heldout3/summary.json` | analyses/primary: annotator A/C_minus_C++ |
| Third sample | Every arm refused all 179 unanswerable queries | `paper/heldout3/summary.json` | unanswerable |
| Third sample | Wrong only under C, both answered & 4 & 4 & 4 & --- & 0 & 0  | `paper/heldout3/summary.json` | analyses/primary: annotator A/C_minus_*/only_C_wrong_both_answered |
| Third sample | Wrong only under this arm, both answered & 77 & 8 & 5 & --- & 0 & 0  | `paper/heldout3/summary.json` | analyses/primary: annotator A/C_minus_*/only_this_wrong_both_answered |
| Third sample | Wrong only under this arm, all queries & 93 & 12 & 5 & --- & 4 & 17  | `paper/heldout3/summary.json` | analyses/primary: annotator A/C_minus_*/only_this_wrong |
| Third sample | C alone is wrong on 4 and B5 alone on 5; against B3, 4 and 8; against B2, 4 and 77 | `paper/heldout3/summary.json` | analyses/primary: annotator A/C_minus_*/only_*_wrong_both_answered |
| Third sample | the rivals' counts are larger -- 5, 12 and 93 -- | `paper/heldout3/summary.json` | analyses/primary: annotator A/C_minus_*/only_this_wrong |
| Third sample | the organism clause fires on none of the 963 labelled rows and the compound clause on one | `paper/heldout3/summary.json` | error_predicate |
| Third sample | C is wrong on 2 queries of 791 (0.25%), B5 on 4, B3 on 9 and B2 on 91 | `paper/heldout3/summary.json` | analyses/A, altered assays counted as usable (post hoc) |
| Third sample | different rows on 90 of the 764 queries both answered, and on the 87 of those where both values parse the resolver's is the higher in 67, the lower in 8 and the same number from a different row in 12 -- 2.07-fold higher in geometric mean (median 1.62; the extremes are 0.0085-fold and 1867-fold) | `paper/heldout3/summary.json` | value_spread.json/B3 |
| Third sample | the differing queries are 87, of which 84 parse: 64 higher, 8 lower, 12 equal, geometric mean 2.07 | `paper/heldout3/summary.json` | value_spread.json/B5 |
| Third sample | against B5 there are 32 of them, the resolver's value higher in 23 and lower in 3, 2.32-fold in geometric mean | `paper/heldout3/summary.json` | value_spread.json/B5/by_quantity/kcat |
| Third sample | Under B5's words the two variants return different rows on 29 of 364 answered queries, and on all 29 both values parse: the median is higher in 25 and equal in 4, never lower, 3.08-fold higher in geometric mean (median 2.17-fold | `paper/heldout3/summary.json` | heldout_median_baselines.json/value_shift/B5 |
| Third sample | B2 differs on 53 of 382, higher in 48 and equal in 5, 4.35-fold in geometric mean | `paper/heldout3/summary.json` | heldout_median_baselines.json/value_shift/B2 |
| Third sample | Under B5's words the error count rises from 4 of 364 to 7 (1.1% to 1.9%); under B3's, from 16 of 376 to 20 (4.3% to 5.3%) | `paper/heldout3/summary.json` | heldout_median_baselines.json/annotators/A |
| Third sample | Errors over queries emph{asked} & 174/382 & 43/382 & 16/382 & 4/382 & 17/382 | `paper/heldout3/summary.json` | heldout_median_baselines.json/errors_over_queries_asked |
| Third sample | the 1077 adjudication rows, SABIO-RK holds 49 | `paper/heldout3/summary.json` | sabiork/papers held |
| Third sample | so 29 rows are recorded indeterminate | `paper/heldout3/summary.json` | sabiork/indeterminate |
| Third sample | That leaves 43 rows, from 24 papers | `paper/heldout3/summary.json` | sabiork/comparable |
| Third sample | disagree on 11 of the 43 rows, which is 25.6%, and on 6 of the 24 papers,
which is 25.0% | `paper/heldout3/summary.json` | sabiork/disagreement rates |
| Third sample | All 11 disagreements run the same way | `paper/heldout3/summary.json` | sabiork/direction |
| Third sample | for 830 of the 1077, the paper it came from and a PubMed link | `paper/heldout3/summary.json` | adjudication/linked |
| Third sample | The 247 without one can be read only against the same commentary | `paper/heldout3/summary.json` | adjudication/unlinked |
| Third sample | caps any advantage at 2.25 percentage points | `paper/heldout3/summary.json` | equivalence/abstract |
| Third sample | caps any advantage at 2.25 points against the one-line filter and 1.28 points against | `paper/heldout3/summary.json` | equivalence/discussion |
| Third sample | 11 of 43 comparable rows (25.6%) were mutant or tagged | `paper/heldout3/summary.json` | sabiork/abstract |
| Third sample | a 465-word prompt given on 24 December 2026 | `paper/heldout3/summary.json` | model_provenance/sample1 prompt |
| Third sample | for the second 350 words on 26 December | `paper/heldout3/summary.json` | model_provenance/sample2 prompt |
| Third sample | for the third 452 words on 27 December | `paper/heldout3/summary.json` | model_provenance/sample3 prompt |
| Third sample | agreed on all fields in 1041 of 1044 tasks here, in 941 of 961 on the second sample and in 960 of 963 on the third | `paper/heldout3/summary.json` | model_provenance/agreement |
| Third sample | all three, 26 rows in total | `paper/heldout3/summary.json` | model_provenance/total disagreements |
| Third sample | B2's error rate goes from 11.26% to 10.87% | `paper/heldout3/summary.json` | order_permutation/B2 |
| Third sample | B3's from 4.26% to 4.65% | `paper/heldout3/summary.json` | order_permutation/B3 |
| Third sample | B5's from 1.10% to 1.56% | `paper/heldout3/summary.json` | order_permutation/B5 |
| Third sample | gives 10.91%, 4.62% and 1.59% in the mean | `paper/heldout3/summary.json` | order_permutation/monte carlo |
| Third sample | worth +0.39 points to B3 (-0.18 to 1.17) | `paper/heldout3/summary.json` | order_permutation/B3 effect |
| Third sample | +0.47 to B5 (-0.15 to 1.34) | `paper/heldout3/summary.json` | order_permutation/B5 effect |
| Third sample | it is worth -0.39 to B2 (-1.56 to 0.85) | `paper/heldout3/summary.json` | order_permutation/B2 effect |
| Third sample | worth 10.16 points on the real page order | `paper/heldout3/summary.json` | order_permutation/words, real order |
| Third sample | and 9.31 with the order destroyed | `paper/heldout3/summary.json` | order_permutation/words, order destroyed |
| Third sample | in src{paper/adjudication/}: 1077 of them | `paper/heldout3/summary.json` | packet.json/total_rows |
| Third sample | 627 decide a score | `paper/heldout3/summary.json` | packet.json/tiers/decides a score |
| Third sample | 300 are rows every annotator called plainly usable | `paper/heldout3/summary.json` | packet.json/tiers/labelled usable |
| Third sample | The remaining 150 audit annotator A | `paper/heldout3/summary.json` | packet.json/tiers/annotator A audit |
| Third sample | the same error verdict on 963 of 963 rows and the same three labels on 960 | `paper/heldout3/summary.json` | agreement |
| S3, guard removal, edits recorded | 232 | `paper/results/ablation.json` | rows |
| S3, guard removal, verdicts | 218: 209 were caught, 8 were not and 1 gave no verdict | `paper/results/ablation.json` | rows |
| S3, guard removal, no longer applied at this commit | 15 | `paper/results/ablation.json` | rows |

## Read by eye

| Where | Number | File | Where in the file |
|---|---|---|---|
| Table 1 | 0.00035; 0.47; 3.9; 3.9; 18 rows; reference 737675 | `paper/results/heldout_rows.csv` | rows of 2.7.1.130, kcat, Aquifex aeolicus, ATP; answers in heldout_queries.csv and heldout_keyword_baselines.json |
| 4, B4 returned the same row as B3 | - | `paper/results/heldout_keyword_baselines.json` | B4 and B3 blocks |
| 4, population; ranked | 8472; 7453 | `paper/heldout/PROTOCOL.md; paper/heldout/ranking.tsv` | Population; lines under the header |
| 4, eligibility and limits | 10; 40; 200; 5 | `paper/heldout/PROTOCOL.md` | Sampling rule; Queries |
| 4, enzymes | 39 | `paper/heldout/fetch_log.tsv` | lines with eligible = yes |
| 4, protocol commit to first page | 13 s | `git log of 9123eea; paper/heldout/fetch_log.tsv` | 2026-12-24T19:26:44Z; 19:26:57Z |
| 4, code commit to results commit | more than 29 h | `git log of d324f2e and 3d131bd` | 2026-12-24T21:28:59Z; 2026-12-26T03:00:20Z |
| 4, earlier run | one row identifier | `paper/heldout/AUDIT.md` | check 4 |
| 4, single-row queries | 270 | `paper/results/heldout_queries.csv` | 382 less the 112 with several rows |
| 5.4, values | 0.00016; 0.0005; G57A | `paper/results/heldout_rows.csv` | rows of 2.7.1.82, 3.1.26.3 (kcat r1 to r3) and 6.1.1.16 (kcat) |
| 5.5, pH pairs | 0.011 and 0.96; 0.05 and 1.83 | `paper/results/heldout_followup.json` | C_reason_given/pH_choices |
| 6, aldose-6-phosphate reductase | 202-fold | `paper/results/heldout_queries.csv` | 1.1.1.200:kcat:a1, c_chosen_because (0.0011 and 0.222) |
| 7, Km of ADP | 0.036; 0.26; 0.49 | `paper/results/heldout_rows.csv` | 6.3.1.21:km:r5 to r7 |
| 7, answers arguably another quantity | 3 | `paper/results/heldout_summary.md` | 1.21.99.4:km:a2, 7.2.2.13:km:a1, 7.2.2.13:ki:a2 |
| 5.6, protocol commit to first page | 34 s | `git log of 70b0011; paper/heldout2/fetch_log.tsv` | 2026-12-26T06:51:56Z; 06:52:30Z |
| 5.6, pages read; enzymes; ranks | 315; 80; from 201 | `paper/heldout2/fetch_log.tsv` | lines; eligible = yes |
| 5.6, errors on one enzyme | 10 | `paper/heldout2/posthoc.json` | C_errors/its_errors |
| 5.7, protocol commit to first page | 1 min 44 s | `git log of e790edd; paper/heldout3/fetch_log.tsv` | 2026-12-27T00:45:40Z; 00:47:24Z |
| 5.7, pages read; enzymes; ranks | 315; 80; from 516 | `paper/heldout3/fetch_log.tsv` | lines; eligible = yes |
| 5.7, arms and the primary outcome | six; C minus C+ | `paper/heldout3/PROTOCOL.md` | Arms; Primary outcome |
| 5.7, the reading rule the protocol fixed | excludes 0, or no difference shown | `paper/heldout3/PROTOCOL.md` | Outcomes, first paragraph |
| 5.7, the detector on C's 15 error rows | no reason for any | `Tests/row_form.py altered_enzyme` | each commentary passed through it; the chimera is named FXIa/PKA4 |
| 2, Davidi et al. | r2 0.62; 3.5-fold | `paper/related_work_notes.md` | abstract, PMID 26951675 |
| 3 and Table S1, bounds | kcat 1e-3 to 1e8 1/s; Km 1e-7 to 1e4 mM | `Tests/fallback_logic.py` | PLAUSIBLE_FOR_SELECTION |
| S3, guard removal, upkeep share | 75 of 209 | `paper/results/ablation_summary.md` | By error class, repo_integrity |
| S3, development set | 12 pages; 5 enzymes; 413 queries | `paper/results/devset_summary.md` | page table; overall |
| Table S4, row 1; row 2 | 82; 196 of 200 | `paper/heldout/DEVIATIONS.md` | entries 1 and 2 |
| Table S4, row 5, answered | 44 of 45 | `paper/heldout/DEVIATIONS.md` | entry 5 |
| Version | 0.7.1 | `CITATION.cff` | version |
