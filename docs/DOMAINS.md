# Domains, and how each is verified

What the engine simulates, what each domain is checked against, and two
things that have bitten people. This was three sections of the root
`README.md` ("Domains", "How the tests are built", "Two gotchas worth
knowing") until 2026-12-24, and is kept here as written. The commands a user
types are in [`docs/USING_CATERVA.md`](USING_CATERVA.md); the engine's own notes
are in [`caterva/README.md`](../caterva/README.md).

## Domains

Five simulation domains, plus the structure and MD setup tools:

**Continuous (antimony → SBML → roadrunner):**
- **Michaelis-Menten**: irreversible single-substrate enzyme kinetics.
  Verified against the implicit closed form `Km·ln(S₀/S) + (S₀−S) = Vmax·t`.
- **Michaelis-Menten with competitive inhibition**: `v = Vmax·S / (Km·(1+I/Ki) + S)`.
  Verified against the apparent-Km closed form `Km_app = Km·(1 + I/Ki)`, and
  against plain Michaelis-Menten exactly at I=0.
- **Composed mechanisms** (`caterva compose`): enzyme steps assembled from
  their own words, with every constant resolved or refused.

**Stochastic (direct Python, no ODE solver):**
- **Gillespie SSA**: exact stochastic simulation (ADR 0009) of a single
  first-order decay A → B. Verified against the closed form
  `E[a(t)] = a₀·e^(−kt)` (the count at time t is exactly Binomial(a₀, e^(−kt)))
  and a hand-verified seeded golden trajectory pinned through the API
  (`test_gillespie_ssa_golden.py`, `gillespieGolden.test.ts`).
- **Gillespie SSA bimolecular**: the same Direct Method for the
  association A + B → C with second-order propensity `k·a·b`, conserved
  `a+c = a₀`, `b+c = b₀`, halting at minor-species exhaustion. Verified
  against the ODE closed form
  `a(t) = (a₀−b₀)/(1 − (b₀/a₀)·e^(−k(a₀−b₀)t))` (equal counts:
  `a(t) = a₀/(1 + k·a₀·t)`) and a hand-verified seeded golden trajectory
  pinned through the API (`test_gillespie_ssa_bimolecular_golden.py`,
  `gillespieBimolecularGolden.test.ts`).
- **Gillespie SSA ensemble** (`simulate_gillespie_ssa_replicates`): runs
  `n_replicates` independent SSA trajectories (first-order or bimolecular)
  and reports the sample mean trajectory on a fixed time grid alongside
  each replicate's final counts, for comparing stochastic spread against
  the deterministic reference. Replicate RNGs are derived deterministically
  from a single master seed (ADR 0005), so a fixed seed reproduces the
  whole ensemble bit-identically.

**Structures and dynamics:**
- **`caterva structure`**: PDB entries grouped by protein (isoforms kept
  apart), every entry cited, ChimeraX script.
- **`caterva md`**: GROMACS setup (AMBER ff99SB-ILDN, TIP3P, PME), each
  mdp setting labelled measured, chosen or cited. Run end to end with
  GROMACS 2021 and in CI.

All stochastic domains share a common RNG convention
(`numpy.random.default_rng(seed)` with `seed: int | None = None`), formalised
in ADR 0005 ([`docs/adr/0005-rng-convention.md`](adr/0005-rng-convention.md)) and enforced automatically by
`scripts/check_rng_convention.py`.

## How the tests are built

The suites deliberately avoid checking the solver against itself. Numerical
claims are verified against one of:

- **Exact closed-form solutions** — the implicit MM solution
  `Km·ln(S₀/S) + (S₀−S) = Vmax·t`, the apparent-Km relation under
  competitive inhibition, and the SSA mean `a₀·e^(−kt)`.
- **An independent integrator** — scipy's `solve_ivp`, which shares no code
  with roadrunner.
- **Physical invariants** — mass and population conservation, monotonicity,
  non-negativity — checked across the input space with Hypothesis.

The suite is mutation-tested: deliberate scientific errors are injected into
the engine (breaking the rate law, disabling validation, loosening solver
tolerances) and confirmed caught, one at a time, as each domain is
built. Every mutation claimed in an implementation report is independently
reproduced by a reviewer before being trusted — see
build record STAGE_01_PART_04 (private since 2026-09-27) and `STAGE_02_PART_04.md` for
the worked examples, including two cases where the original claimed blast
radius was wrong and got corrected.

## Two gotchas worth knowing

**`gamma` is reserved.** Antimony treats `gamma` as the built-in gamma
function, so a parameter named `gamma` is a hard parse error. The recovery rate
is emitted as `gamma_rate`; the Python API still takes `gamma`, and generated
models carry a comment explaining the rename.

**Plausibility bounds are shared.** `KM_PLAUSIBLE_MIN_MM` and
`KM_PLAUSIBLE_MAX_MM` must stay identical between `brenda_client.py` and
`caterva_engine.py`. They drifted once (1e3 vs 1e4), which meant a Km of
5000 mM was flagged by the literature layer and then silently accepted as
confirmed by the simulation layer. `caterva/tests/test_brenda_integration.py` now pins
them together.
