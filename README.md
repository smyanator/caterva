# Caterva

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/Logo-dark.png">
    <img src="Logo.png" alt="caterva" width="420">
  </picture>
</p>

<p align="center">
  <strong>Mechanistic models whose every number says where it came from.</strong><br>
  Caterva builds enzyme-kinetics models and molecular-dynamics setups, fills
  their constants from the literature with the reference each came from, and
  leaves a labelled placeholder where nobody has measured one.
</p>

<p align="center">
  <a href="https://github.com/smyanator/caterva/actions/workflows/tests.yml"><img alt="tests" src="https://github.com/smyanator/caterva/actions/workflows/tests.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/smyanator/caterva/releases/latest"><img alt="latest release" src="https://img.shields.io/github/v/release/smyanator/caterva?color=1D201A"></a>
  <a href="https://doi.org/10.5281/zenodo.25858867"><img alt="DOI" src="https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25858867-1D201A"></a>
  <a href="LICENSE"><img alt="Apache-2.0" src="https://img.shields.io/badge/license-Apache--2.0-1D201A"></a>
  <img alt="Python 3.10 to 3.13" src="https://img.shields.io/badge/python-3.10%20%E2%80%93%203.13-1D201A">
</p>

<p align="center">
  <a href="docs/USING_CATERVA.md">User guide</a> ·
  <a href="docs/INSTALL.md">Install</a> ·
  <a href="https://github.com/smyanator/caterva/releases/latest">Download</a> ·
  <a href="START_HERE.md">Contributing: start here</a> ·
  <a href="SECURITY.md">Security</a>
</p>

> **Caterva is not Tellurium.**
>
> [Tellurium](https://tellurium.analogmachine.org/) is an established
> systems-biology environment from the Sauro lab at the University of
> Washington and collaborators including Lucian Smith and Matthias König.
> Caterva is an unaffiliated personal project. It is not a fork of
> Tellurium, not endorsed by its authors, and makes no claim to their work.
>
> Caterva is a *consumer* of that ecosystem: it runs on libRoadRunner and
> generates Antimony, both of which come from that group. It was called Terrium until 2026-09-27, a name too
> close to Tellurium's: it led one researcher to reasonably read a
> cold email as a false claim of credit. It is Caterva now, so the
> two cannot be mistaken for each other.

## Get it

**Mac app.** Download `Caterva-<version>-macos-arm64.dmg` from the
[latest release](https://github.com/smyanator/caterva/releases/latest) and
drag Caterva to Applications. It runs on Apple silicon only (macOS 14 or
later; there is no Intel build). The app is not signed with an Apple
Developer ID and not notarised, so macOS asks you to confirm the first time
you open it. [docs/INSTALL_MACOS.md](docs/INSTALL_MACOS.md) has every step,
including how to check the download against its SHA-256.

**Python wheel.** Download the wheel from the same release page, then:

```bash
pip install caterva-<version>-py3-none-any.whl
caterva compose "Michaelis-Menten kinetics of human hexokinase on glucose"
```

It needs Python 3.10–3.13. Use the release wheel, not `pip install` of a
checkout: the literature search is put into the wheel at release time.

**From source.**

```bash
git clone https://github.com/smyanator/caterva.git
cd caterva
make setup     # creates .venv, installs everything (2-5 min)
make demo      # prints a full report from a saved BRENDA page, no network
make check     # verifies the stack genuinely works
make test      # runs all 10,276 tests (7,954 engine + 2,322 literature)
```

The release page also has a folder per platform that runs without Python.
That, Windows, Docker and what to do when a step fails (`make doctor`) are in
[docs/INSTALL.md](docs/INSTALL.md).

## A 60-second example

```bash
caterva compose "Michaelis-Menten kinetics of human hexokinase on glucose"
```

The report it prints is long. These lines are from it, unedited:

```
VERDICT: GROUNDED

Qualified: EC 2.7.1.1 is 5 proteins in human and no --isoform was given; every cited row names GCK, so these are GCK's constants, not the other proteins'.

Qualified: reaction_Km is a K0.5 with a Hill coefficient of 1.8 (GCK's), not a Michaelis-Menten Km, so this hyperbolic model approximates a cooperative enzyme.
```

```
- Read 'hexokinase' in your description as EC 2.7.1.1 (hexokinase): accepted name matches exactly.
- Read 'human' in your description as Homo sapiens.

| quantity | value | origin | source |
|---|---|---|---|
| `reaction_Km` | 6.3 mM | literature (Homo sapiens) | BRENDA ref 739603 |
| `reaction_kcat` | 40.1 1/s | literature (Homo sapiens) | BRENDA ref 739603 |
```

Both constants are measured and cited, and the report still does not let
them pass unqualified: it says which of the five human hexokinases the rows
belong to, and that the "Km" is a half-saturation constant of a cooperative
enzyme. Further down it lists the other published values (3.8 to 6.3 mM for
the Km) and the starting amounts that are yours to set.

This output is from BRENDA's page for EC 2.7.1.1 as recorded on 2026-09-28
and committed under `Tests/fixtures/recorded/`.
`Tests/test_isozyme_notice_in_compose.py` runs the command against that
recording and asserts these rows. A live run reads BRENDA as it is today, so
it can differ if BRENDA has changed since.

## What it does

Five simulation domains (plain and competitively inhibited Michaelis-Menten,
composed mechanisms, and first-order and bimolecular Gillespie SSA) and a
set of structure and dynamics tools, all behind one command:

| command | what it does |
|---|---|
| `caterva compose` | builds a model from a described mechanism and fills Km, kcat and Ki from BRENDA, each with its reference |
| `caterva rates` | fits your own measured initial rates and sets the result beside the cited values |
| `caterva enzyme` | lists every enzyme a name could mean, with EC numbers; works offline |
| `caterva sim` | exact stochastic chemical kinetics (Gillespie SSA) |
| `caterva structure` | finds an enzyme's PDB entries, each cited, and writes a ChimeraX script |
| `caterva prepare` | audits a PDB entry before simulation: mutations, chain breaks, truncated side chains, ranked by distance to the catalytic residues |
| `caterva md` | writes a GROMACS setup in which every setting is measured, chosen or cited |
| `caterva analyze` | measures catalytic geometry and active-site flexibility across replicas |
| `caterva bind` | turns cited Ki values into the binding free energy a calculation is held to |
| `caterva complex`, `caterva fep` | poses a ligand from the crystal structure and sets up an absolute binding free-energy calculation judged against a cited Ki |
| `caterva why`, `caterva verify` | trace a number to the saved bytes it came from, and re-check a saved bundle offline |
| `caterva studio` | a local window onto all of the above (this is what the Mac app opens) |

`caterva` with no arguments prints a quick start, and
[docs/USING_CATERVA.md](docs/USING_CATERVA.md) is the guide. The domains and
what each is verified against are in [docs/DOMAINS.md](docs/DOMAINS.md); the
TypeScript CLI in `src/cli/` is described in
[docs/guides/TYPESCRIPT_CLI.md](docs/guides/TYPESCRIPT_CLI.md). Epidemiology,
PCR, population genetics and the other domains archived on 2026-09-27 are in
[archive/legacy_domains/](archive/legacy_domains/README.md); Caterva v0.4.0
still runs them.

## What it refuses to do

**It does not invent a constant.** If no measurement is found, the constant
stays a labelled placeholder or the run stops. No default is substituted.

**It does not ask for a citation where none can exist.** A report separates
two kinds of number:

| | examples | where it comes from |
|---|---|---|
| measured quantity | Km, kcat, Ki | a paper, named beside the value |
| experimental condition | starting concentrations, run length | you, and the report marks it as yours |

Lactate dehydrogenase, pyruvate, human, from the TypeScript CLI:

```
Parameters and where they came from
  s0    10 mM      user
  e0    0.001 mM   user
  km    0.03 mM    brenda_exact  BRENDA ref 286469
  vmax  0.25 mM/s  brenda_cross_species → kcat x [E]0  BRENDA ref 741355
        ⚠ measured in Oryctolagus cuniculus, not the organism requested
```

**It does not quietly swap in another organism.** A value from a different
species is refused unless you ask for it, and then only from an organism in
the same taxonomic class, with the warning shown above. This follows a
recommendation from Lisa Jeske of the BRENDA curation team, recorded in
[ADR 0024](docs/adr/0024-refusing-versus-defaulting-an-unsourced-parameter.md).
It is a recommendation about behaviour, not an endorsement of Caterva.

**It does not average papers that disagree.** Asked for the Km of human
lactate dehydrogenase for (S)-lactate, the saved BRENDA page holds
10.73 mM and 21.78 mM (BRENDA ref 740253, healthy breast tissue and breast
cancer tissue). The report returns the first, lists both, runs the model at
each, and says the spread is not an uncertainty estimate.

**It does not report "nothing found" when the lookup failed.** Found, not in
the literature, and could not look are three outcomes with three exit codes.

## How it is checked

```
caterva/
└── tests/     7,954 tests   the engine
Tests/
└── ...        2,322 tests   the literature layer
scripts/       79 guard scripts
docs/adr/      182 decision records
```

- Across the five simulation domains, numerical claims are checked against
  an exact closed-form solution, an independent integrator (SciPy's
  `solve_ivp`) or a physical invariant such as conservation, and not
  against the solver's own earlier output
  ([docs/DOMAINS.md](docs/DOMAINS.md)).
- The guard scripts fail the build when a document stops matching the
  repository. The counts above are measured by
  `scripts/check_documented_counts.py`. The hexokinase report and the
  lactate dehydrogenase block on this page are each compared by a test with
  what the code returns from a committed BRENDA page.
- CI runs the guards and both suites. `make pr` runs them locally and lists
  the CI steps it could not run.
- The decision records say what went wrong as well as what was decided, and
  the corrections in [CHANGELOG.md](CHANGELOG.md) are kept, not removed.

What the checks do not cover: a live lookup is only as good as the database
it reads, and a passing suite says nothing about a paper's own error. No
person or institution has endorsed Caterva
([docs/ENDORSEMENTS.md](docs/ENDORSEMENTS.md)); what outside reviewers said,
and what changed because of it, is in
[docs/EXPERT_FEEDBACK.md](docs/EXPERT_FEEDBACK.md).

## Paper

[`paper/`](paper/) holds a manuscript draft and the experiments behind it,
with the scripts and recorded data needed to re-run them. It is a draft and
has not been peer reviewed.

Its main result does not flatter the tool. On 382 lookups over 39 enzymes
Caterva had never been tested on, a lookup that ignores BRENDA's commentary
returned a mutant, tagged or otherwise altered enzyme in 11.3% of answers.
Caterva did so in 4.6%, and a one-line filter that drops rows saying "mutant"
or a similar word in 4.3%. No advantage of Caterva over that filter was
detected. The labels behind these figures were assigned by an AI annotator
and no expert has checked them ([`paper/README.md`](paper/README.md)).

## Cite

[`CITATION.cff`](CITATION.cff) is the citation record (GitHub's "Cite this
repository" button reads it): Smyan Reddy, *Caterva*,
<https://github.com/smyanator/caterva>, with the version you used. If a
constant Caterva reported ends up in your work, cite the paper it names and
the database it came from. Caterva is not a substitute for either.

## Data sources and licences

| source | used for | terms |
|---|---|---|
| [BRENDA](https://www.brenda-enzymes.org/) (Leibniz Institute DSMZ) | Km, kcat, Ki and their references | CC BY 4.0 |
| [ExPASy ENZYME](https://enzyme.expasy.org/) (SIB Swiss Institute of Bioinformatics) | enzyme names and EC numbers | CC BY 4.0 |
| [UniProt](https://www.uniprot.org/) | which protein and isoform a row belongs to | CC BY 4.0 |
| NCBI Taxonomy and PubChem (U.S. National Library of Medicine) | organism relatedness, compound identity | public domain in the United States |
| PubMed (NCBI) | finding and identifying papers | only identifiers (PMIDs, DOIs) are stored, no article text |

[`NOTICE`](NOTICE) is the authoritative record: where each source's data
appears in this repository, how it was modified, how to cite it, and the
two sources (KEGG and the CORE API) whose terms are still unresolved. KEGG is
off unless you enable it.

## Contributing

[START_HERE.md](START_HERE.md) is the one page to read first, and
[CONTRIBUTING.md](CONTRIBUTING.md) has the rules. `make pr` runs what CI
runs. Report vulnerabilities through [SECURITY.md](SECURITY.md). The full
documentation map is [docs/README.md](docs/README.md).

## License

Apache-2.0: see [LICENSE](LICENSE). [NOTICE](NOTICE) lists the third-party
software and data Caterva builds on and the terms each comes under.
