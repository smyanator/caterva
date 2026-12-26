# ADR 0183: A slow turnover is carried when it is all there is, and said to be slow

**Status:** Accepted, implemented

**Date:** 2026-12-26

**Relates to:** ADR 0003 (the plausibility constants shared across layers;
unchanged), ADR 0029 (what a row measured decides whether it is used), ADR
0182 (implausible rows are set aside before the median is taken; that part is
unchanged)

## Context

A kcat below 1e-3 1/s is set aside when BRENDA has a faster row for the same
question. That rule came from human carbonic anhydrase and CO2, where rows run
from 1e-06 to 1.4e6 1/s and the minimum was once carried as grounded.

The same bound was used for a second decision: when *every* row was below it,
nothing was reported, because "the choice would still be a number no enzyme
has". The held-out benchmark (`paper/results/`, commit `d324f2e`) showed that
to be false. It refused:

| EC | organism, substrate | kcat (1/s) | BRENDA ref |
|---|---|---|---|
| 2.7.1.82 | human ethanolamine kinase, ethanolamine | 0.00016 | 642040 |
| 3.1.26.3 | Drosophila Dicer-2, 515 bp dsRNA | 0.0005 | 716223 |

Ten rows on those 39 pages that name no mutant are below the bound, in four EC
numbers, and none of the ones asked about had a faster row to prefer.

## Decision

The two decisions get two bounds.

* **Setting aside** stays at 1e-3 1/s. Beside an ordinary row, a value of 5e-4
  is more likely a slip than a measurement, and there is something better to
  carry.
* **Refusing** moves to one turnover a day, 1/86400 = 1.2e-5 1/s
  (`KCAT_WITHHOLD_BELOW_PER_S`). Below it nothing is reported, as before.

A value between them is carried, with a note on the row: how many hours one
turnover takes, that BRENDA has no faster row for the question, that a unit
slip would look the same, and to check the paper.

`KCAT_PLAUSIBLE_MIN_PER_S` (1e-6, ADR 0003) is not touched.

## Why not the alternatives

* **Keep refusing.** Caterva's rule is to refuse to invent a constant. This
  one is published and cited. Refusing it hides a measurement from someone who
  could check it.
* **Drop the lower bound.** A kcat of 1e-6 1/s with no company is a day or
  more per turnover; the carbonic anhydrase row shows what such rows are.
* **Carry it silently.** Then a per-minute value entered as per-second reads
  as grounded. The note is the point of the change.

## Consequences

A slow unit slip that stands alone is now carried with a warning where it used
to be refused. One turnover a day is a line drawn by judgement, not measured.
The bound was moved after seeing the benchmark's pages, so those pages cannot
be used to claim the change made Caterva more accurate.
`Tests/test_heldout_benchmark_faults.py` holds both rows, the row still set
aside, and the row still refused.
