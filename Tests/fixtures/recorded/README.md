# Recorded answers from BRENDA, NCBI, UniProt and PubChem

Real responses, fetched from the services and stored unmodified (gzipped),
so that tests which exercise the whole literature path do not fail when a
database is slow or down. They are read only when the API server's test
configuration (`Science-Agent-Pipeline/artifacts/api-server/vitest.config.ts`)
or a test names this directory. Nothing else sets the variables, and
`Tests/test_recorded_env_is_test_only.py` fails if anything outside test
configuration does: the product always fetches live, because a recorded
answer served to a user would be presented as the database's current one.

Two layers, one policy: a request with a recording is answered from it; a
request with none goes live exactly as it would without this directory.

That policy fails open, and the API server's suite is the one place where
that is a liability rather than a convenience: see "Failing closed" below.

## Failing closed (`CATERVA_RECORDED_ONLY`)

A request with no recording goes live, so adding a lookup is never a test
failure about a missing file. The cost is that a test suite can acquire a
network dependency without anyone deciding to: a test file starts sending a
payload nobody recorded, the suite goes on passing because the live answer
agrees, and the dependency is invisible until the database is slow. That is
not hypothetical here. It happened twice, both times to the API server's
suite, both times reported as a failed assertion or a 60 s timeout on a head
whose diff touched nothing that suite runs:

- 2026-09-28, five hexokinase tests, on BRENDA returning HTTP 500;
- 2026-12-27, `gapClassification.test.ts`'s "still refuses a Km for a named
  enzyme it could not find", on a slow fetch of the 4.58 MB EC 2.7.11.24
  page outlasting the suite's hang guard. Other tests in the same job logged
  BRENDA 503s without failing, which is the same dependency being absorbed
  rather than reported.

`CATERVA_RECORDED_ONLY` closes that door for the suite that sets it. With it
set, a request that COULD have been recorded and was not raises
`http_retry.RecordingMissing` instead of going live:

- `fetch_brenda_html` raises for an EC with no `brenda_<ec>.html.gz`, naming
  the path to write;
- `retry_get` raises for any other recordable GET with no recording, naming
  the request, the directory and `scripts/record_http_fixtures.py`.

It replays nothing extra and relaxes no assertion: every recorded request is
answered exactly as before, and the tests that depend on those answers are
unchanged. What changes is *when* a new network dependency shows up — on the
day the payload is added, as a message about a file in `Tests/`, rather than
months later as a timeout about a database.

Where that message lands depends on what the test asserts, and it is worth
being exact about it, because one of these is louder than the other:

- a test that asserts a value fails, because the lookup that would have
  produced it did not happen. The raised message is the failure.
- a test that asserts a *refusal* still passes, because a lookup that could
  not read a page is a refusal. Measured by deleting
  `brenda_2.7.11.24.html.gz` and re-running `gapClassification.test.ts`: six
  of six still passed, nothing reached the network, and the runner's
  `choiceRefusal` carried the whole message -- the missing path, the URL to
  fetch, and the recorder to run -- into its answer. So the remedy is in
  front of whoever reads it, but in that one shape it does not redden the
  build. The thing it always does, in both shapes, is keep the request off
  the network, which is what made the build red in the first place.

Two requests still go live with it set, both deliberately:

- one that may carry a credential, which `replay_key` refuses to key. A
  request carrying a key is a different request and must not be answered
  from a file in a public repository, so a developer who runs the suite with
  `NCBI_API_KEY` set gets live NCBI calls, exactly as this file says below.
- one made by a client that does not go through `retry_get`. Nothing in the
  literature layer does; this variable is a policy, not a sandbox. The
  recorder's offline step is the sandbox: it replaces httpx's transport
  outright, which is why `scripts/record_http_fixtures.py` is what proves a
  recording set is complete.

`Science-Agent-Pipeline/artifacts/api-server/vitest.config.ts` sets it, and
is the only thing that does. `scripts/record_http_fixtures.py` and
`paper/heldout/run_heldout.py` remove it from the environments they build,
because recording live is the one job it would prevent.
`Tests/test_http_replay.py` pins each behaviour above, and
`Tests/test_recorded_env_is_test_only.py` holds the variable to the same
test-configuration-only policy as the other three.

## BRENDA pages (`CATERVA_BRENDA_RECORDED`)

Read by `Tests/brenda_client.py` `fetch_brenda_html` when
`CATERVA_BRENDA_RECORDED` names this directory. An EC with no recorded page
is fetched live, unless `CATERVA_RECORDED_ONLY` is set too, which makes the
missing page an error naming the file to write (see "Failing closed" above).

| file | source | fetched | sha256 of the uncompressed page |
|---|---|---|---|
| brenda_2.7.1.1.html.gz | https://www.brenda-enzymes.org/enzyme.php?ecno=2.7.1.1 | 2026-09-28 | 3a69b492abcd7253b301d7a002f60d52a971ba9352a3a2559ec5f12f5060ef91 |
| brenda_2.7.11.24.html.gz | https://www.brenda-enzymes.org/enzyme.php?ecno=2.7.11.24 | 2026-12-27 | 825b769b7b95e13abd5dcc70cf69852e23a2df2ee2ff26510fc42605f0662425 |
| brenda_reference_2.7.1.1_641068.html.gz | https://www.brenda-enzymes.org/literature.php?e=2.7.1.1&r=641068 | 2026-10-17 | 71fac47bc48e1ce9454639cc75ff871c2893f7dda1c0ce4ef75d9932b62215fe |
| brenda_reference_2.7.1.1_739603.html.gz | https://www.brenda-enzymes.org/literature.php?e=2.7.1.1&r=739603 | 2026-10-17 | 0857c7d6843a94a6f9c6ea2955efe84b8db432a97eb1e6e31219507ee6c4b2bf |
| brenda_reference_2.7.1.1_640237.html.gz | https://www.brenda-enzymes.org/literature.php?e=2.7.1.1&r=640237 | 2026-10-17 | a5bc9b1f76b3ca069dea1a828b0aa2e738f516d8ba6070ae651f3d4f4447f932 |
| brenda_reference_2.7.1.1_674942.html.gz | https://www.brenda-enzymes.org/literature.php?e=2.7.1.1&r=674942 | 2026-10-17 | d9021946708b8b2083846a4afa71fbffad030eeae037863bcdde3715a72a41ab |
| brenda_reference_2.7.1.1_702867.html.gz | https://www.brenda-enzymes.org/literature.php?e=2.7.1.1&r=702867 | 2026-10-17 | b7d8f386837d86e515b9a9d2ba105d03295b93bf39c186a69877252e0c5d694e |
| brenda_reference_2.7.1.1_640261.html.gz | https://www.brenda-enzymes.org/literature.php?e=2.7.1.1&r=640261 | 2026-10-17 | d4c6a701af32602e67302264ce26fe59722eb4407d8bd2269307c56253448e8f |

The `brenda_reference_2.7.1.1_<ref>.html.gz` pages are BRENDA's literature
pages for six references of EC 2.7.1.1 (authors, title, journal, year,
PubMed link), fetched 2026-10-17. They are not read by `fetch_brenda_html`
and no environment variable serves them: `caterva/evidence/showcase.py`
reads them directly to pin the cited papers beside the enzyme page, and
`caterva/tests/test_evidence_references.py` parses them. The product
fetches the same URL live through `http_retry.retry_get`
(`caterva/evidence/capture.py`, `capture_reference`).

Recorded after BRENDA returned HTTP 500 for this page in three CI runs on
2026-09-28 (five hexokinase tests failed on an outage, not a defect). BRENDA
data are licensed CC BY 4.0; cite BRENDA (Chang et al. 2021, Nucleic Acids
Res. 49:D498, doi:10.1093/nar/gkaa1025) with any value taken from them.
To refresh: fetch the URL again, gzip it here, update the hash and date.

Nearly every API-test payload is hexokinase, EC 2.7.1.1, or has no EC
number at all. One is not: `gapClassification.test.ts` sends "michaelis
menten kinetics for a MAP kinase cascade", which the reader resolves to EC
2.7.11.24, and that page is 4.58 MB. It was fetched live until 2026-12-27,
and when BRENDA slowed down it took longer than the suite's 60 s hang guard
and failed the job three times in a row, on three heads whose diffs touched
nothing the API server runs. It is recorded here now, for the same reason
the hexokinase page is. The recorder below refuses to finish if a payload
fetched any BRENDA page live.

Recording that page left one live request behind it. With the page in hand,
the runner resolves EC 2.7.11.24 and then asks UniProt for the reviewed
human accession of that EC -- a request the earlier recording never saw,
because the live BRENDA fetch it followed was what the tests used to do. It
was recorded on 2026-12-27 as an EC-only payload, the one the API server
sends once the EC is known.

Running the whole suite that day with `CATERVA_HTTP_RECORD` pointed at an
empty directory -- the test that settles the question, because it writes a
file for every request that goes live -- then showed two more payloads the
November recording had missed, both from `frontDoorCoverage.test.ts`:
hexokinase with an EC and no substrate, and `map kinase` with the substrate
`negative feedback`. The second is the only payload in the suite that
reaches PubMed: with no EC resolved and no BRENDA row to match, the runner
falls back to a literature search (two esearches and an esummary). Both are
recorded, and the same empty-directory run now writes nothing at all.

## Everything else the runner asks (`CATERVA_HTTP_RECORDED`, `http/`)

Read by `Tests/http_retry.py` `retry_get`, the one function every other
literature-layer GET goes through, when `CATERVA_HTTP_RECORDED` names
`http/`. A request with no recording goes live, unless
`CATERVA_RECORDED_ONLY` is set too (see "Failing closed" above).

One human hexokinase Km lookup makes 15 distinct requests of three services
(recorded 2026-09-30 UTC): two NCBI Taxonomy esearches (the organism, and
"lymphocytes" read from a row's commentary), one UniProt search for the
accession, and twelve PubChem name-to-CID and parent-CID lookups for the
compounds and names in the rows' commentary. Those tests timed out in CI
whenever NCBI or PubChem was slow.

| service | host | what is recorded | licence |
|---|---|---|---|
| NCBI Taxonomy | eutils.ncbi.nlm.nih.gov | esearch for Homo sapiens, Escherichia coli, Saccharomyces cerevisiae (`[Scientific Name]`) and "lymphocytes" | US Government work, public domain within the US |
| UniProt | rest.uniprot.org | the reviewed-accession search for EC 2.7.1.1 in taxa 9606, 562 and 4932. Only 9606 returns one (P19367). The other two return `{"results":[]}`: the reviewed yeast hexokinases (P04806, P04807) are filed under the strain taxon 559292, not 4932, and no reviewed E. coli entry carries EC 2.7.1.1 under any E. coli taxon (both checked 2026-09-30 with `taxonomy_id:`, which includes strains); name searches for the eight non-enzyme names the tests send, which return no results. (A name search for "hexokinase" was recorded too and is gone: the runner now resolves enzyme names in the enzyme nomenclature that ships with Caterva, and asks UniProt only for a name that does not hold, so no request was made for it) | CC BY 4.0 (https://www.uniprot.org/help/license); cite The UniProt Consortium, Nucleic Acids Res. 53:D609 (2025), doi:10.1093/nar/gkae1010 |
| PubChem | pubchem.ncbi.nlm.nih.gov | name-to-CID for 13 names (eight of them 404, "No CID found") and parent-CID for 5 CIDs (one 404) | public domain within the US; NOTICE |

41 files, 14,660 bytes, all fetched 2026-09-30 (UTC); UniProt release
2026_03 was current. The per-file detail is in the files themselves.

**Format.** One gzipped JSON file per request, named by the sha256 of the
request's key: the method, the URL, the query parameters as httpx sends
them, sorted, every request header except `User-Agent`, `Accept-Encoding`
and `Connection`, and whether redirects were followed. The file holds that
key, the fetch date, the status, the content-type, the final URL and the
body. On replay the stored key must equal the computed one, or the file is
ignored. gzip's timestamp is zeroed, so re-recording an unchanged answer
changes no bytes.

**What is never recorded.** A request that may carry a credential is
neither written here nor answered from here. The two the literature layer
really sends are an NCBI `api_key` parameter (attached when `NCBI_API_KEY`
is set) and CORE's `Authorization: Bearer` header. The rule is not a list
of those two spellings:

- Request headers are an allowlist. Only `Accept`, `Accept-Language` and
  `Range` are stored in a key (`KEYED_HEADERS`); `User-Agent`,
  `Accept-Encoding` and `Connection` are dropped; a request with any other
  header (`Authorization`, `Cookie`, `X-Auth-Token`,
  `Ocp-Apim-Subscription-Key`, or one nobody has thought of) goes live.
- A query parameter is refused when a word of its name is a credential
  word, however it is spelled or joined (`api_key`, `apiKey`, `api_token`,
  `accesstoken`, `client_secret`, `X-Amz-Signature`, `sig`), and so is an
  `email` parameter. `CREDENTIAL_WORDS` and `CREDENTIAL_FRAGMENTS` in
  `http_retry.py` hold the words.
- So is `auth=`, `cookies=`, a user:password in the URL, and a response
  whose final URL, after redirects, carries a credential parameter.

`Tests/test_http_replay.py` also reads every committed recording without
consulting those rules: nothing on the request side may be shaped like a
key, and no file may contain the value of any credential variable set in
the environment the test runs in. So a developer who runs the API tests
with `NCBI_API_KEY` set gets live NCBI calls, by design: a request that
carries a key is a different request, and the key must not reach a file in
a public repository. Throttles (429) and server errors (5xx) are never
recorded either, so a refresh cannot commit an outage.

**A damaged file.** A file under a recording's name that cannot be read as
one (not gzip, truncated, not JSON, no status or body) is treated as
absent: the request goes live and a `RuntimeWarning` names the file. Re-run
the recorder to replace it.

**Which requests, and why.** `MANIFEST.json` lists the 16 runner payloads
the API tests send, the test files that send each one, the recordings each
one needs and the answer the live run gave (value, citation, taxon id).
They were found by running every API test file with `CATERVA_PYTHON` pointed
at a wrapper that logged each payload, and, for the route tests that need a
listening socket, by calling `resolveQuery` and `groundAnnotatedModel` with
the queries and models those tests post. `Tests/test_http_replay.py` runs
each payload through the real runner with every network send made
impossible and holds it to the recorded answer.

### Refreshing, or adding a payload

1. If an API test starts sending a new payload, add it to `PAYLOADS` in
   `scripts/record_http_fixtures.py`, with a comment naming the test.
2. Run, from the repository root, with the network available:

       python scripts/record_http_fixtures.py

   It unsets `NCBI_API_KEY`, `CORE_API_KEY` and `CATERVA_ENABLE_KEGG` for
   the runs and records each payload live into its own directory. Then it
   runs every payload again from the recordings with httpx's transport
   replaced by one that logs and refuses every request (and every proxy
   variable pointed at a closed port), and requires three things of each
   run: no request tried the network, it read exactly the recordings it
   made, and it gave the live run's answer. Only then does it replace
   `http/` with exactly that set and rewrite `MANIFEST.json`. The answer
   alone would not do: the runner absorbs a failed PubChem lookup, so with
   a PubChem recording deleted the hexokinase payloads still give their
   recorded answers.
3. If it stops because a payload fetched a BRENDA page live, record that
   page as `brenda_<ec>.html.gz` (above), add its row, and run it again.
4. Update the counts and dates in this file, and commit `http/` together
   with it.

`python scripts/record_http_fixtures.py --check` fetches nothing. It runs
the same offline step on the committed recordings, holding each payload to
the answer and the recordings `MANIFEST.json` lists for it, and checks that
`MANIFEST.json` lists exactly the files in `http/`. Re-recording on
2026-09-30 with the network available produced files byte-identical to the
committed ones.
