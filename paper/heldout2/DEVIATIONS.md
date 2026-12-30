# Second held-out benchmark: deviations and events

Nothing in `PROTOCOL.md`, `labels/GUIDE.md` or the scoring in `benchmark.py` was changed after the first page was read.

| # | What | Effect |
|---|---|---|
| 1 | The page walk stopped and was resumed at the same page several times (dropped connections; once to move its working files out of the repository). | None: the pages read are the ranking in order, none skipped (315 pages, 80 eligible). |
| 2 | The run was cut off by a time limit at enzyme 66, before it wrote any result, and started again from its saved web answers. | None on answers: an offline re-run gives the same `queries.csv`. |
| 3 | Two requests to NCBI were refused once for rate (`run_meta.json`) and answered on retry. This machine's network address was removed from the two saved error messages. | None. |
| 4 | The 961 rows were given to each annotator as four parts, not the five batch files. Each annotator is therefore four AI agents, which did not see each other's labels. | Labels differ between parts for borderline cases. Annotator B calls five of the ten "variant I22/S175" rows usable and five variant; annotator A calls all ten variant. All ten are answers of Caterva, so this one question moves Caterva minus B3 by about 1.25 points. |
| 5 | Nine labels in `annotator_B/part_1.tsv` contradict the row's own words (three rows saying "mutant" are not labelled variant; four giving only pH and temperature are), as if written one line off. Found by review after scoring. They are listed in `posthoc.py` and left as given in the label file. | None on annotator A, whose labels the primary result uses. With the nine put right, annotator B counts 36 wrong for Caterva, 30 for B3 and 19 for B5 (as given: 40, 34, 23); the differences do not change. |
| 6 | `posthoc.py` was written after the scores were known. | Marked post hoc wherever it is used. |

What the annotators reported as unclear in the guide is in `labels/annotator_reports.json`. The main gaps are natural polymorphisms, activators that are also metal ions, and membrane preparations.
