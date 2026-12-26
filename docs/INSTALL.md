# Installing Caterva

The [README](../README.md) gives the three usual routes in a few lines each.
This page is the detail behind them: what the release page holds, what each
artifact can and cannot do, how long a source install takes, and what to do
on Windows or in a container. Most of it was in the README until 2026-12-24
and is kept here as it was written.

| you want | use | detail |
|---|---|---|
| the app on an Apple-silicon Mac | the disk image | [`docs/INSTALL_MACOS.md`](INSTALL_MACOS.md) |
| the `caterva` command in your own Python | the release wheel | [below](#the-wheel) |
| the command with no Python at all | the per-platform folder | [below](#the-app-folder) |
| to change the code, or run the tests | a checkout and `make setup` | [below](#from-source) |

## What is on the release page

The repository and its [Releases page](https://github.com/smyanator/caterva/releases)
are public. Every version tagged from v0.3.0 on is published there by CI
(v0.2.0 and the first three v0.3.0 candidates have no release there, and
v0.1.0's release page predates that CI and carries no files), after it has
rebuilt, reinstalled and run what it attaches: a one-folder app per platform
that runs without Python, a Python wheel, the source, and a disk image for
Macs. The disk image first shipped in the v0.5.0 release candidates;
v0.6.0 is the first final release with it, because 0.5.0 and 0.5.1 were
released only as candidates. Every file is listed with its SHA-256 in
`SHA256SUMS` on the release page. The release notes for each version are in
[`releases/`](releases/).

**Real constants with real citations** work from the wheel, the folder and
the Mac app as well as from a checkout (the literature search ships in
every artifact, first in the v0.5.0 release candidates and first in a final
release in v0.6.0; it reads BRENDA, NCBI, UniProt and PubChem live and
needs a network connection).
`compose "Michaelis Menten" --subject 1.1.1.27 --organism "Homo sapiens" --substrate pyruvate`
builds the mechanism with those constants already in it, each row naming its
reference and any constant the search could not find still marked a
placeholder (ADR 0178). The sentence alone does the same:
`compose "Michaelis-Menten kinetics of human hexokinase on glucose"` reads
EC 2.7.1.1, Homo sapiens and D-glucose from it, says how it read each word,
and refuses a name that is several enzymes with each one named (ADR 0181).
`make cite EC=1.1.1.27 SUBSTRATE=pyruvate
ORGANISM="Homo sapiens"`, in a checkout, prints the constant alone, with the
papers that disagree and the conditions it was measured under.

## The wheel

```bash
pip install caterva-<version>-py3-none-any.whl   # the wheel, from the release page
caterva compose "a toggle switch between two repressors"
```

The wheel needs Python 3.10–3.13; on a newer `python3`, pip refuses it, so
make the virtual environment with a 3.10–3.13 interpreter. Install the
release wheel rather than `pip install` of a checkout: the literature layer
is filled in at release time, so a checkout installed with pip has no
literature search and every cited constant stays a placeholder. In a
checkout, use `make setup`.

The wheel carries no built Studio page: `caterva studio` there starts, and
serves a page saying the page is not built and how to build it.

## The app folder

```bash
tar xzf caterva-<version>-macos-arm64.tar.gz   # or linux-x86_64.tar.gz, windows-x86_64.zip
cd caterva && xattr -dr com.apple.quarantine .   # macOS only, once (unsigned folder)
./caterva compose "a toggle switch between two repressors"
```

The folders are not code-signed; macOS quarantines the folder and Windows
SmartScreen asks once, and `README.txt` inside each folder gives the exact
step for its platform (on Windows, run `.\caterva.exe` from a terminal in
the folder). Like the wheel, the plain folder carries no built Studio page.

## The Mac app

[`docs/INSTALL_MACOS.md`](INSTALL_MACOS.md) is the whole procedure: what to
download, how to check it, the first open, updates and uninstalling. In
short it needs Apple silicon and macOS 14 or later, there is no Intel build,
and the app is not signed with an Apple Developer ID and not notarised, so
macOS asks you to approve the first open.
[`docs/studio/README.md`](studio/README.md) says what each screen runs and how
the app is built.

## From source

```bash
git clone https://github.com/smyanator/caterva.git
cd caterva
make setup     # creates .venv, installs everything (2-5 min)
make check     # verifies the stack genuinely works
make demo      # a full report from a saved BRENDA page, no network
make test      # the engine suite, then the literature suite
```

`make setup` needs an interpreter in the supported window and downloads
about 120 MB of prebuilt wheels for the direct pins alone — libroadrunner is
50 MB of it. Every direct pin in `requirements.txt` publishes a wheel, so
nothing in that set compiles from source on x86_64 Linux, macOS or Windows.
Expect two to five minutes, and expect pip to print nothing at all while it
resolves.

`make check` is not a version-string check. It builds a real Michaelis-Menten
model, translates it to SBML, integrates it, and compares the result to the
exact closed-form solution. If it passes, the numerics are trustworthy.

**If anything above fails, run `make doctor`.** It reports every interpreter
it found and their versions, whether `.venv` exists and runs, which of the
seven required packages import and at what version against the pin, and
whether Node is present for the TypeScript guards — then lists what to do
about each. It prints what it checked, not just a verdict.

### `make demo`

No network, no BRENDA account, no Node. It reads a saved BRENDA page
committed under `Tests/fixtures/`, runs the real report builder — the same
one the CLI spawns — and prints the document a student would hand in: the
Km with its reference, the values you chose marked as yours, what the
published measurements disagree about, and a section listing what Caterva
refused to do and why.

Because it uses a saved page it demonstrates the pipeline rather than a live
lookup, and **the document says so itself** rather than leaving you to work
it out. Drop `--fixture` from the command it prints at the end to run the
same thing against BRENDA.

### How long the tests take

**`make test` takes a few minutes**, and prints nothing per-file while it
runs. That is normal. It is written here because the absence of a figure is
what makes a slow suite look like a broken one.

Measured on GitHub's `ubuntu-latest` runners (CI run 36368330079,
2026-09-28), `-p no:randomly`:

| suite | time |
|---|---|
| `caterva/tests` (engine) | 4.5-10 min |
| `Tests/` (literature) | ~5 min |

How many tests each suite holds is deliberately absent from this page: the
figures are stated once, in the README, and checked there by
`check_documented_counts.py`, and a second copy here would be a number that
drifts with nothing watching it.

`make test-sim` and `make test-lit` run one half each if you only changed
one, `make test-fast` skips the slow property and robustness suites, and
`pytest --durations=10` names the slowest tests when you want to know where
the time went.

### Caterva Studio from a checkout

`make studio` builds the page (needs Node 22 and pnpm) and opens it in your
browser. [`docs/studio/README.md`](studio/README.md) has the rest.

## Requirements

**Python 3.10–3.13.** This is a hard constraint, not a preference.
`libroadrunner` 2.8.0 and `numpy` 2.2.6 publish wheels through cp313 and keep
the cp310 floor (verified against PyPI). The 2.9.x libroadrunner line drops
cp310, so we stay on 2.8.0. See
[ADR 0014](adr/0014-python-version-support.md).

## Do not `pip install tellurium`

The umbrella `tellurium` package pulls in `python-libcombine` and
`python-libnuml`, which exist to handle COMBINE archives and numerical markup.
Caterva uses neither. On any platform without prebuilt wheels for them, the
install dies at the cmake step.

Install the three packages that actually do the work instead — they are already
in `requirements.txt`:

| Package | Role |
|---|---|
| `libroadrunner` | ODE integration |
| `antimony` | human-readable model definition → SBML |
| `python-libsbml` | SBML validation |

## Windows

The Makefile is POSIX shell — the interpreter resolver uses `command -v` and
shell functions, and every recipe calls `.venv/bin/...`, which a Windows
venv spells `.venv\Scripts\`. Use **WSL2** or the Dev Container below; both
are ordinary Linux from that point on, and both are what this project
actually exercises.

Nothing under the Makefile is Windows-specific — the steps are plain pip and
pytest — so the native equivalents are in
[CONTRIBUTING.md](../CONTRIBUTING.md#windows). They have not been run on a
Windows machine by anyone here; if they fail, that is a bug worth reporting
rather than something you are doing wrong.

## Sandbox (Docker / Dev Containers)

If you'd rather not touch your local Python at all, there's a container that
gives you the same verified environment:

```bash
docker build -f .devcontainer/Dockerfile -t caterva-sandbox .
docker run -it --rm caterva-sandbox
# you're now in a shell where check_env.py has already passed
```

The `-f` matters. The Dockerfile at the repository root is a different
image: it builds the Node API server that `docker-compose.yml` runs and
contains no Python interpreter. The Python sandbox lives in
`.devcontainer/Dockerfile`.

This is also wired up as a [Dev Container](https://containers.dev/) — open
the repo in VS Code with the Dev Containers extension installed and it'll
offer to build and attach automatically. It adds Node 22 on top of the
Python image, because `scripts/verify_build.py --quick` type-checks
TypeScript and needs `npx`. Run `npm install` once inside it before using
that command; `node_modules` is not baked into the image.

## The archived resolvers

The opt-in population-genetics resolver, the epidemiology resolver and
`requirements-popgen.txt` (stdpopsim, GPL-3.0-or-later) moved to
[`archive/legacy_domains/`](../archive/legacy_domains/README.md) on 2026-11-01.
The Wright-Fisher and epidemiology domains they once served were archived
on 2026-09-27, after v0.4.0 (the last release that runs them). The API
server's science agent kept calling both resolvers until 2026-10-31
([ADR 0180](adr/0180-v7-every-public-number-measured-derived-or-removed.md)),
so v0.6.0 is the last release that ships them.
