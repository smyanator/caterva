# legacy/

Directories kept as a record. Nothing here is part of the supported product:
the package, the Studio app, the API server and the release build do not
import, build or ship anything under `legacy/`.

| directory | what it is |
|---|---|
| [`advanced_analysis/`](advanced_analysis/README.md) | One script (`scripts/generate_figures.py`), the ten figures it wrote, and a README that mostly describes an analysis system that was planned and not built; the README says which parts exist. Several figures are of domains archived on 2026-09-27 (SIR, SEIR, Wright-Fisher, PCR, Monte Carlo), and the script calls engine functions that left with them (`simulate_sir`, `simulate_seir` and `simulate_pcr` are not in the current engine), so it cannot redraw those figures as written. At the repository root as `advanced_analysis/` until 2026-12-24. |

Two things still read this directory, so that its files do not rot unseen:
`scripts/check_pins_resolve.py` resolves `advanced_analysis/requirements.txt`,
and `caterva/tests/test_advanced_analysis_notice_matches_reality.py` checks
that the README's "not built" notice is still true.

## What was considered for this directory and stayed where it was

The owner approved moving five directories here if nothing depended on where
they are. Four of them have dependencies on their location, so they stayed
(decided 2026-12-24):

- `archive/legacy_domains/` — the archived simulation domains. The path is
  stated in messages the API server returns, in the public site's text, in
  NOTICE, in comments inside the released package, and in a guard and a test
  that check the archive is where those say it is. Releases up to 0.7.1 name
  that path, and moving it would make them wrong.
- `mule/` — the MuleRun listing page. Its README says it still ships. The
  reviewed-image register, the hidden-text baseline
  (`scripts/trojan-baseline.json`) and several guards are keyed on its paths.
- `landing/` — the hand-written verification console that `caterva-site/src`
  carries a copy of. The TypeScript guard type-checks it as a workspace one
  level below the root, and four public-claims guards scan it there.
- `caterva-site/` — the public page. It is live, with its own CI job and
  `make test-site`.
