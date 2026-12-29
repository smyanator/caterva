# First surviving row against median surviving row (post hoc)

Rules and reasoning: `paper/heldout/median_baselines.py`. First sample only, because it is the only
one that labelled every matching row. AI labels, unadjudicated. Intervals: enzyme-cluster bootstrap,
95%. Nothing here is registered by any protocol.

## What changes when the arm takes the median instead of the first survivor

| filter | answered | several survivors | different row | both parse | median higher / lower / equal | geometric mean | median | largest |
|---|---|---|---|---|---|---|---|---|
| B2 | 382 | 112 | 53 | 53 | 48 / 0 / 5 | 4.354 | 2.276 | 1000.0 |
| B3 | 376 | 93 | 29 | 29 | 25 / 0 / 4 | 3.295 | 2.169 | 1000.0 |
| B4 | 376 | 93 | 29 | 29 | 25 / 0 / 4 | 3.295 | 2.169 | 1000.0 |
| B5 | 364 | 85 | 29 | 29 | 25 / 0 / 4 | 3.077 | 2.169 | 1000.0 |

## What it costs on the attribution score

| arm | errors, of answered | interval | usable answers | variant / tagged / altered |
|---|---|---|---|---|
| B2-first | 43/382 = 11.3% | 6.9 to 16.3 | 325 | 33 / 7 / 3 |
| B2-median | 43/382 = 11.3% | 6.5 to 16.8 | 325 | 32 / 6 / 5 |
| B3-first | 16/376 = 4.3% | 1.9 to 6.9 | 346 | 2 / 11 / 3 |
| B3-median | 20/376 = 5.3% | 2.2 to 9.2 | 341 | 2 / 11 / 7 |
| B4-first | 16/376 = 4.3% | 1.9 to 6.9 | 346 | 2 / 11 / 3 |
| B4-median | 20/376 = 5.3% | 2.2 to 9.2 | 341 | 2 / 11 / 7 |
| B5-first | 4/364 = 1.1% | 0.3 to 2.3 | 346 | 1 / 0 / 3 |
| B5-median | 7/364 = 1.9% | 0.3 to 4.6 | 342 | 1 / 0 / 6 |

Annotator B's counts are in the JSON.
