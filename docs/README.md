# `docs/` — why things are the way they are

If you are new, do not start here. Start with
[`START_HERE.md`](../START_HERE.md) and come back when you hit something
that makes no sense.

## What each document is for

| document | read it when |
|---|---|
| [`OWNER_CHECKLIST.md`](OWNER_CHECKLIST.md) | you own this repository and want the exact steps left on your side: a clean copy, checking a build, publishing a release |
| [`INSTALL.md`](INSTALL.md) | you want to install it: what the release page holds, the wheel, the app folder, a source checkout, how long things take, Windows, the container |
| [`INSTALL_MACOS.md`](INSTALL_MACOS.md) | you want the Mac app: download, checksum, the first open of an app that is not notarised, updates, uninstalling |
| [`USING_CATERVA.md`](USING_CATERVA.md) | you want to USE Caterva: what to type first, how to read a report, a recipe per question |
| [`studio/`](studio/README.md) | you want to know what each Caterva Studio screen runs, or how the Mac app is built |
| [`guides/TYPESCRIPT_CLI.md`](guides/TYPESCRIPT_CLI.md) | you are using the TypeScript CLI (`scientific resolve`, `simulate`, `sweep`) from a checkout |
| [`DOMAINS.md`](DOMAINS.md) | you want to know what the engine simulates, what each domain is verified against, and two things that have bitten people |
| [`ENDORSEMENTS.md`](ENDORSEMENTS.md) | you want to know who has endorsed Caterva (nobody has; the file keeps that on the record) |
| [`CONSTITUTION.md`](CONSTITUTION.md) | you want the engineering rules in full, stated once |
| [`adr/`](adr/README.md) | you want to know *why* a specific design is the way it is |
| [`EXPERT_FEEDBACK.md`](EXPERT_FEEDBACK.md) | you want to know what reviewers outside the project said and what changed because of it |
| [`API.md`](API.md) | you are calling the HTTP API |
| [`REPO_MAP.md`](REPO_MAP.md) | you want to know which repository a file would go to under the planned split (not carried out: today there is one repository) |
| [`AGENT_BRIEF.md`](AGENT_BRIEF.md) | you are an AI agent working on this repo, or setting one going |
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | you want the shape of the system on one page: which layer does what, and which decision record decided it |
| [`PUBLISHING.md`](PUBLISHING.md), [`INFRASTRUCTURE_DECISION.md`](INFRASTRUCTURE_DECISION.md), [`ARCHIVE_TRIAGE.md`](ARCHIVE_TRIAGE.md) | narrower, one-topic records |
| [`api/`](api/), [`operations/`](operations/), [`guides/`](guides/), [`science/`](science/), [`history/`](history/) | you want one of the topic documents that used to sit at the repository root. They are not all current: [`ARCHIVE_TRIAGE.md`](ARCHIVE_TRIAGE.md) classifies the ones it covers, under their old root names; the metrics, monitoring and OpenAPI documents arrived after it and are unclassified |
| [`releases/`](releases/v0.3.0.md) | you want to know what a tagged version contains, and what it does not |
| [`status/`](status/2026-09-21.md) | you want a dated snapshot of where the repository stands: figures, open problems, next steps, and what going public still needs |

`INSTALL.md`, `DOMAINS.md` and `guides/TYPESCRIPT_CLI.md` were sections of
the root `README.md` until 2026-12-24, when the README was cut down to a
front page. They are present-tense documents and the same guards read them
that read the README.

Outside `docs/`: [`../paper/`](../paper/) holds a manuscript draft and its
experiments (a draft, not peer reviewed), and [`../legacy/`](../legacy/README.md)
holds directories kept as a record, which are not part of the supported
product.

## API server documentation

`Science-Agent-Pipeline/artifacts/api-server/` has its own docs, covering the
parts of the stack the ADRs and the README don't (day-to-day usage of the
running server, not the science behind it):

- [`API_USER_GUIDE.md`](../Science-Agent-Pipeline/artifacts/api-server/API_USER_GUIDE.md)
  — natural-language query syntax, every domain's parameters and real
  current defaults, response shapes, error codes.
- [`INTEGRATION_EXAMPLES.md`](../Science-Agent-Pipeline/artifacts/api-server/INTEGRATION_EXAMPLES.md)
  — working Python/JS client code, including SSE job-progress streaming.
- [`DEPLOYMENT_GUIDE.md`](../Science-Agent-Pipeline/artifacts/api-server/DEPLOYMENT_GUIDE.md)
  and [`OPERATIONS_RUNBOOK.md`](../Science-Agent-Pipeline/artifacts/api-server/OPERATIONS_RUNBOOK.md)
  — running and operating the server.
- [`SECURITY_HARDENING.md`](../Science-Agent-Pipeline/artifacts/api-server/SECURITY_HARDENING.md)
  — current security posture and hardening options.
- [`TESTING_AND_CI_CD.md`](../Science-Agent-Pipeline/artifacts/api-server/TESTING_AND_CI_CD.md)
  — the api-server's own vitest suite and the real `.github/workflows/tests.yml`
  pipeline.

These were first drafted ahead of the code they described and, on audit,
contained fabricated infrastructure (Kubernetes manifests, Prometheus/Grafana,
AWS Secrets Manager, invented test counts and coverage percentages) presented
as if already built. They've since been corrected against a live read of the
actual source: implemented behavior is described as implemented, and anything
without corresponding code — mostly in the deployment/ops/security docs — is
marked **"Proposed — not yet implemented"** rather than removed, so the
guidance isn't lost but also isn't mistaken for the current state of the
running server. Same discipline as the ADRs: a claim these docs make about the
API should be checkable against `Science-Agent-Pipeline/artifacts/api-server/src`,
not taken on faith. (This section was in the root `README.md` until
2026-12-24.)

## The ADRs

Numbered decision records, `docs/adr/NNNN-slug.md`, indexed in
[`adr/README.md`](adr/README.md).

They are unusual in one way that matters: **each one states what was *not*
done as prominently as what was**, and most of them record a defect the
decision was a response to — often a defect in an earlier ADR's
implementation. Several document checks that could not fail, written by the
same people who wrote the rule against them.

If you are looking for the ones that explain the project's character, read
0012/0013 (measured quantity vs experimental condition), 0024 (a refusal
must name what it refused), 0027 (a value computed and discarded at a
boundary), and 0055 (a hardcoded 37 °C that made two shipped warnings
unreachable).

**Claim the next free number by checking `ls docs/adr/` immediately before
you write**, and re-check before you save. Concurrent agents consume numbers
quickly and collisions have happened five times.

## Two kinds of document, and one rule about editing

**Present-tense docs** describe how things are now: this file,
`CONSTITUTION.md`, `API.md`, `REPO_MAP.md`, `AGENT_BRIEF.md`, `INSTALL.md`,
`DOMAINS.md`, `guides/TYPESCRIPT_CLI.md`, `../START_HERE.md`,
`../CONTRIBUTING.md`, `../README.md`. When reality
changes, these change. `scripts/check_documented_counts.py` fails the build
when one of them states a count that no longer matches the repository.

**Historical records** describe what was true on a date and are **never
rewritten**: `EXPERT_FEEDBACK.md`, `ARCHIVE_TRIAGE.md`, everything in
`Business/build-stages/`, and each ADR once accepted. A superseded ADR gets
a new ADR pointing at it, not an edit.

This distinction is load-bearing. The staleness guard deliberately skips the
historical files — flagging *"46 ADRs"* in a record of a pass when there were
46 would be flagging the truth.

## Writing here

Comments and docs explain **why**, not what. The valuable one says what went
wrong and what it cost. This codebase is full of them and they are the
reason the same bug has not landed four times.
