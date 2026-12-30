# Second held-out benchmark: scores

Written by `benchmark.py score`. AI labels, no human adjudication. Percent; brackets: 95% enzyme-cluster
bootstrap intervals. Rates are per query asked unless the column says otherwise.

## primary: annotator A (800 queries)

| policy | answered | wrong | wrong per query | usable per query | wrong, of answered |
|---|---|---|---|---|---|
| B2 | 800 | 117 | 14.62 [10.63, 19.07] | 81.25 [76.3, 85.82] | 14.62 [10.63, 19.07] |
| B3 | 783 | 30 | 3.75 [1.93, 5.94] | 89.62 [85.43, 93.32] | 3.83 [1.98, 6.05] |
| B5 | 774 | 19 | 2.38 [0.89, 4.41] | 89.75 [85.54, 93.45] | 2.45 [0.92, 4.55] |
| C | 786 | 40 | 5.0 [2.36, 8.37] | 89.5 [85.28, 93.27] | 5.09 [2.4, 8.51] |

| C minus | wrong per query | usable per query | wrong, both answered | only C wrong / only it wrong |
|---|---|---|---|---|
| B2 | -9.62 [-12.81, -6.7] | 8.25 [5.47, 11.31] | -8.52 [-11.6, -5.78] | 4 / 81 |
| B3 | 1.25 [-0.51, 4.15] | -0.12 [-1.02, 0.75] | 0.0 [-0.72, 0.74] | 14 / 4 |
| B5 | 2.62 [0.51, 5.7] | -0.25 [-1.12, 0.61] | 0.26 [-0.38, 0.92] | 23 / 2 |

## annotator B (800 queries)

| policy | answered | wrong | wrong per query | usable per query | wrong, of answered |
|---|---|---|---|---|---|
| B2 | 800 | 113 | 14.12 [10.76, 17.72] | 81.75 [77.53, 85.84] | 14.12 [10.76, 17.72] |
| B3 | 783 | 34 | 4.25 [2.44, 6.4] | 89.12 [85.04, 92.73] | 4.34 [2.51, 6.53] |
| B5 | 774 | 23 | 2.88 [1.36, 4.86] | 89.25 [85.18, 92.86] | 2.97 [1.4, 5.02] |
| C | 786 | 40 | 5.0 [2.89, 7.41] | 89.5 [86.01, 92.73] | 5.09 [2.94, 7.53] |

| C minus | wrong per query | usable per query | wrong, both answered | only C wrong / only it wrong |
|---|---|---|---|---|
| B2 | -9.12 [-12.16, -6.31] | 7.75 [5.11, 10.64] | -8.02 [-10.92, -5.41] | 4 / 77 |
| B3 | 0.75 [-0.37, 2.32] | 0.38 [-0.88, 1.98] | 0.13 [-0.52, 0.81] | 9 / 3 |
| B5 | 2.12 [0.64, 3.91] | 0.25 [-0.95, 1.84] | 0.39 [-0.13, 1.0] | 18 / 1 |

## wrong only if both annotators say so (800 queries)

| policy | answered | wrong | wrong per query | usable per query | wrong, of answered |
|---|---|---|---|---|---|
| B2 | 800 | 108 | 13.5 [10.05, 17.12] | 80.62 [75.79, 85.18] | 13.5 [10.05, 17.12] |
| B3 | 783 | 29 | 3.62 [1.84, 5.8] | 88.88 [84.73, 92.55] | 3.7 [1.88, 5.91] |
| B5 | 774 | 18 | 2.25 [0.78, 4.26] | 89.0 [84.83, 92.71] | 2.33 [0.8, 4.41] |
| C | 786 | 34 | 4.25 [2.18, 6.67] | 88.62 [84.4, 92.38] | 4.33 [2.22, 6.77] |

| C minus | wrong per query | usable per query | wrong, both answered | only C wrong / only it wrong |
|---|---|---|---|---|
| B2 | -9.25 [-12.34, -6.39] | 8.0 [5.28, 11.0] | -8.14 [-11.11, -5.5] | 4 / 78 |
| B3 | 0.62 [-0.51, 2.21] | -0.25 [-1.13, 0.6] | 0.0 [-0.72, 0.74] | 9 / 4 |
| B5 | 2.0 [0.5, 3.79] | -0.38 [-1.21, 0.39] | 0.26 [-0.38, 0.92] | 18 / 2 |

## A, unsure or computed counted as wrong (800 queries)

| policy | answered | wrong | wrong per query | usable per query | wrong, of answered |
|---|---|---|---|---|---|
| B2 | 800 | 118 | 14.75 [10.76, 19.18] | 81.25 [76.3, 85.82] | 14.75 [10.76, 19.18] |
| B3 | 783 | 31 | 3.88 [2.06, 6.06] | 89.62 [85.43, 93.32] | 3.96 [2.1, 6.16] |
| B5 | 774 | 20 | 2.5 [1.0, 4.51] | 89.75 [85.54, 93.45] | 2.58 [1.04, 4.65] |
| C | 786 | 41 | 5.12 [2.46, 8.5] | 89.5 [85.28, 93.27] | 5.22 [2.5, 8.66] |

| C minus | wrong per query | usable per query | wrong, both answered | only C wrong / only it wrong |
|---|---|---|---|---|
| B2 | -9.62 [-12.81, -6.7] | 8.25 [5.47, 11.31] | -8.52 [-11.6, -5.78] | 4 / 81 |
| B3 | 1.25 [-0.51, 4.15] | -0.12 [-1.02, 0.75] | 0.0 [-0.72, 0.74] | 14 / 4 |
| B5 | 2.62 [0.51, 5.7] | -0.25 [-1.12, 0.61] | 0.26 [-0.38, 0.92] | 23 / 2 |

## A, tagged counted as usable (800 queries)

| policy | answered | wrong | wrong per query | usable per query | wrong, of answered |
|---|---|---|---|---|---|
| B2 | 800 | 113 | 14.12 [10.17, 18.59] | 81.75 [76.82, 86.33] | 14.12 [10.17, 18.59] |
| B3 | 783 | 26 | 3.25 [1.51, 5.38] | 90.12 [85.94, 93.78] | 3.32 [1.54, 5.49] |
| B5 | 774 | 18 | 2.25 [0.78, 4.26] | 89.88 [85.64, 93.6] | 2.33 [0.8, 4.41] |
| C | 786 | 36 | 4.5 [1.9, 7.86] | 90.0 [85.75, 93.73] | 4.58 [1.94, 7.99] |

| C minus | wrong per query | usable per query | wrong, both answered | only C wrong / only it wrong |
|---|---|---|---|---|
| B2 | -9.62 [-12.81, -6.7] | 8.25 [5.47, 11.31] | -8.52 [-11.6, -5.78] | 4 / 81 |
| B3 | 1.25 [-0.51, 4.15] | -0.12 [-1.02, 0.75] | 0.0 [-0.72, 0.74] | 14 / 4 |
| B5 | 2.25 [0.25, 5.29] | 0.12 [-0.87, 1.14] | 0.26 [-0.38, 0.92] | 20 / 2 |

## A, queries with several matching rows (267 queries)

| policy | answered | wrong | wrong per query | usable per query | wrong, of answered |
|---|---|---|---|---|---|
| B2 | 267 | 97 | 36.33 [28.69, 43.69] | 55.81 [48.29, 64.23] | 36.33 [28.69, 43.69] |
| B3 | 256 | 16 | 5.99 [2.95, 9.62] | 80.9 [72.79, 88.46] | 6.25 [3.1, 10.04] |
| B5 | 253 | 11 | 4.12 [1.62, 7.34] | 81.27 [73.19, 88.84] | 4.35 [1.71, 7.73] |
| C | 257 | 21 | 7.87 [3.26, 13.36] | 80.52 [72.49, 88.14] | 8.17 [3.4, 13.85] |

| C minus | wrong per query | usable per query | wrong, both answered | only C wrong / only it wrong |
|---|---|---|---|---|
| B2 | -28.46 [-35.64, -21.12] | 24.72 [17.62, 31.62] | -26.07 [-32.94, -19.13] | 4 / 80 |
| B3 | 1.87 [-1.61, 6.46] | -0.37 [-2.81, 2.12] | 0.0 [-2.2, 2.22] | 9 / 4 |
| B5 | 3.75 [0.0, 8.36] | -0.75 [-3.06, 1.61] | 0.8 [-1.18, 2.77] | 12 / 2 |

## undisclosed errors

```
{
 "annotator A": {
  "B2": {
   "undisclosed": 117,
   "queries": 800
  },
  "B3": {
   "undisclosed": 30,
   "queries": 800
  },
  "B5": {
   "undisclosed": 19,
   "queries": 800
  },
  "C": {
   "undisclosed": 25,
   "queries": 800
  },
  "C_minus_B2": {
   "points": -11.5,
   "cluster_bootstrap_95": [
    -14.91,
    -8.27
   ]
  },
  "C_minus_B3": {
   "points": -0.62,
   "cluster_bootstrap_95": [
    -3.43,
    2.71
   ]
  },
  "C_minus_B5": {
   "points": 0.75,
   "cluster_bootstrap_95": [
    -1.9,
    4.0
   ]
  }
 },
 "annotator B": {
  "B2": {
   "undisclosed": 113,
   "queries": 800
  },
  "B3": {
   "undisclosed": 34,
   "queries": 800
  },
  "B5": {
   "undisclosed": 23,
   "queries": 800
  },
  "C": {
   "undisclosed": 25,
   "queries": 800
  },
  "C_minus_B2": {
   "points": -11.0,
   "cluster_bootstrap_95": [
    -14.3,
    -7.89
   ]
  },
  "C_minus_B3": {
   "points": -1.12,
   "cluster_bootstrap_95": [
    -3.37,
    1.02
   ]
  },
  "C_minus_B5": {
   "points": 0.25,
   "cluster_bootstrap_95": [
    -1.89,
    2.15
   ]
  }
 }
}
```

## agreement

```
{
 "rows": 961,
 "same_error_verdict": 946,
 "both_error": 116,
 "same_three_labels": 941
}
```

## error classes annotator A

```
{
 "B2": {
  "variant": 96,
  "altered": 17,
  "tagged": 4
 },
 "B3": {
  "altered": 17,
  "tagged": 4,
  "variant": 9
 },
 "B5": {
  "altered": 16,
  "variant": 2,
  "tagged": 1
 },
 "C": {
  "altered": 19,
  "tagged": 4,
  "variant": 17
 }
}
```

## unanswerable

```
{
 "B2": {
  "queries": 191,
  "answered": 0
 },
 "B3": {
  "queries": 191,
  "answered": 0
 },
 "B5": {
  "queries": 191,
  "answered": 0
 },
 "C": {
  "queries": 191,
  "answered": 0
 }
}
```
