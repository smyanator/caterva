# The TypeScript command line (`scientific`)

This page was the "Using it" section of the root `README.md` until
2026-12-24, when the README was cut down to a front page. The text is as it
stood there, with two differences that are marked where they occur.

It describes the TypeScript CLI in `src/cli/`, which runs from a checkout
with Node installed. The `caterva` command that the release wheel, the app
folder and the Mac app install is the Python one; its guide is
[`docs/USING_CATERVA.md`](../USING_CATERVA.md).

> **Not re-run when it was moved.** The example blocks below were not
> executed on 2026-12-24: the TypeScript toolchain was not installed on the
> machine the move was made on. The provenance block under "Run a simulation
> with everything sourced" is the one held to the resolver's real answer by
> `Tests/test_front_page_example_is_what_the_tool_produces.py` (the same
> block is on the README). The others show the layout of the output and
> should be read that way until someone runs them again.

The point of the tool is the provenance: every number it reports says where
it came from, and anything it cannot source it refuses to invent.

```bash
npx ts-node src/cli/scientificCLI.ts help
```

## Look up a measured parameter

```bash
scientific resolve "lactate dehydrogenase" \
  --substrate pyruvate --organism "Homo sapiens"
```

```
✓ KM = 0.03 mM

  System    lactate dehydrogenase / pyruvate
  Organism  Homo sapiens
  Source    brenda_exact
  Citation  BRENDA ref 286469
```

> **Corrected 2026-12-24.** Until then this block read `KM = 2.5 mM` with
> `BRENDA ref 740253`. No committed BRENDA page supports that pairing: in
> `Tests/fixtures/brenda_ldh_fixture.html` reference 740253 holds the human
> (S)-lactate and NAD+ rows, and the human pyruvate rows are 0.03 mM
> (reference 286469) and 0.398 mM (reference 286442). The value and
> reference shown now are what the resolver returns for this query against
> that page, which `Tests/test_front_page_example_is_what_the_tool_produces.py`
> asserts. The layout of the block is unchanged and was not re-run.

When the organism you asked for has no measurement, Caterva does **not**
quietly hand you another organism's:

```
✗ No KM measured in Homo sapiens for this system.

  BRENDA holds a KM for Oryctolagus cuniculus and Sus scrofa.
  Kinetic parameters are species-specific, so it was not substituted.
  Re-run with --allow-cross-species to use one, understanding that the
  resulting model is not a model of the organism you asked for.
```

That refusal is deliberate. It follows a recommendation from Lisa Jeske of
the BRENDA curation team: *"The simulation should rather abort or leave the
value empty if there is no exact organism match, instead of providing
incorrect data."* See [ADR 0024](../adr/0024-refusing-versus-defaulting-an-unsourced-parameter.md).

Opting in does not disable judgement. Candidates must still share a
taxonomic **class** with the organism you asked about, checked live against
NCBI Taxonomy — so a second mammal is offered and a *Plasmodium falciparum*
value for a mouse is not:

```
✗ Cross-species use was enabled, and no candidate passed the relatedness check.

  Plasmodium falciparum and Mus musculus diverge above the class level —
  their nearest shared ranked ancestor is the domain Eukaryota.

  Enabling cross-species data permits a value from a related organism;
  it does not permit one from any organism.
```

It resolves through BRENDA (exact match, then cross-species) and then
PubMed, and reports **three outcomes with three exit codes**:

| exit | meaning |
|---|---|
| 0 | found — a real measurement with its unit, organism and citation |
| 2 | the literature genuinely has nothing for this system |
| 1 | the lookup could not be performed at all |

Most tools collapse the last two. They are different facts, and a tool that
reports "no result" when it actually could not reach the registry teaches
you to read an absence of evidence as evidence of absence.

`--quantity km|ki|kcat` picks which measured parameter. `--json` for scripting.

Add `--allow-cross-species` to accept a value measured in a different but
sufficiently related organism when yours has none. Off by default, and
candidates must still pass an NCBI Taxonomy relatedness check.

Add `--allow-altered` to accept a value from a row that says it measured an
altered enzyme (tagged, fused, truncated, chemically modified, a named
variant) when no other row is left after the organism, isoform and
inhibition-mode checks. Off by default: the refusal lists those rows and what
each measured (ADR 0184). `resolve`, `simulate --resolve` and `report` take
it.

## Run a simulation with everything sourced

```bash
scientific simulate mm --resolve \
  --enzyme "lactate dehydrogenase" --substrate pyruvate \
  --organism "Homo sapiens" --s0 10mM --enzyme-conc 0.001mM
```

```
Parameters and where they came from
  s0    10 mM      user
  e0    0.001 mM   user
  km    0.03 mM    brenda_exact  BRENDA ref 286469
  vmax  0.25 mM/s  brenda_cross_species → kcat x [E]0  BRENDA ref 741355
        ⚠ measured in Oryctolagus cuniculus, not the organism requested

  2 of 4 parameter(s) carry a literature citation.

Result
  initial    10.0000 mM
  final      7.5395 mM
  points     101
```

Anything it cannot source stops the run rather than being defaulted. Vmax is
not a BRENDA table — it is `kcat × [E]₀`, and BRENDA does not report an
enzyme concentration, so `--enzyme-conc` is required to bridge it.

**Write units onto the numbers.** `--km 5.2mM`, `--vmax 12.8uM/min`. A bare
number is accepted, but the assumed unit is reported — a Vmax in mM/s read
as μM/min is wrong by a factor of 60,000.

## Ask whether a shaky number matters

```bash
scientific simulate mm --resolve ... --sensitivity
```

```
Sensitivity  (±10% on each parameter)
  s0      13.2%   user
  vmax     3.3%   brenda_exact → kcat x [E]0
  km       0.1%   brenda_cross_species
```

> **Read this block for its layout.** It labels `km` as cross-species and
> `vmax` as exact, while the provenance block above labels them the other
> way round. The two were written at different times and this one was not
> re-run on 2026-12-24.

Sensitivity on its own is ordinary. Paired with provenance it answers the
question you actually have: *my Km is a rabbit value — does that change my
conclusion?* Here it does not (0.1%), while the substrate concentration you
chose moves the answer 13.2%.

The report separates two different problems: a **weakly sourced
measurement** that is load-bearing means *measure it for your own system*;
a **load-bearing choice you made** means *state it precisely in your
methods*.

## Inhibition models

Human lactate dehydrogenase (EC 1.1.1.27) with a named inhibitor:

```bash
scientific simulate mm --resolve --model noncompetitive \
  --ec 1.1.1.27 --substrate pyruvate --organism "Homo sapiens" \
  --inhibitor "3-[7-(2,4-dimethoxypyrimidin-5-yl)-3-sulfamoylquinolin-4-yl]aminobenzoic acid" \
  --vmax 0.01mM/s --s0 10mM --i0 0.001mM
# -> Ki 0.00252 mM (BRENDA ref 739793): the row stating noncompetitive
#    inhibition versus pyruvate, not the 0.00059 mM competitive-versus-NADH
#    row, because this model is noncompetitive. Vmax is yours: BRENDA holds
#    no human LDH kcat to derive it from.
```

`--model mm|competitive|noncompetitive|product`. The Ki is looked up under
`--inhibitor` (BRENDA files a Ki under its inhibitor; without one the run
refuses rather than asking for a Ki "of" the substrate), for the model's
inhibition mode, with its own citation. Competitive inhibition uses the engine's
first-class domain; non-competitive and product inhibition are emitted as
SBML and run through the engine's `sbml` escape hatch — the same solver
either way, never a second simulator.

Supplying a Ki and running plain `mm` will prompt you: that combination
silently discards the inhibitor.

## Sweep a parameter

```bash
scientific sweep mm --parameter s0 --range 2:10:2 --km 0.5mM --vmax 0.1mM/s
```

```
      2  1.2393
      6  5.0829
     10  9.0499

  shape  ▁▃▄▆█
  trend  increasing  (slope 1.96e+0)
```

> **Known not to match.** [`docs/FIRST_TASKS.md`](../FIRST_TASKS.md), task 8,
> records that `sweep` ignored the declared units when it was checked and
> printed a straight line (0.1 to 0.5) for this command, not the numbers
> above. The block is kept as it stood in the README; it was not re-run on
> 2026-12-24, so whether that defect is still open is not known here.

Points that break the pattern are flagged separately — usually where the
model stops behaving the way the rest of the range does.

## Past runs

```bash
scientific history
```

Every `--resolve` run is recorded with its full provenance to
`~/.caterva/history.json`, so a job id printed today still means something
tomorrow.

## Environment

| variable | effect |
|---|---|
| `CATERVA_CONTACT_EMAIL` | identifies you to CrossRef's polite pool (better rate limits) |
| `CATERVA_SKIP_DOI_VERIFICATION=1` | skip registry lookups offline. Results become **unverified**, never verified |
| `CATERVA_ALLOW_UNVERIFIED_CITATIONS=1` | accept unverified citations. Cannot rescue a *rejected* one |
| `CATERVA_HISTORY_FILE` | where run history is kept |
| `CATERVA_PYTHON` | which interpreter runs the engine |
