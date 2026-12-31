import { defineConfig } from "vitest/config";
import path from "node:path";

export default defineConfig({
  resolve: {
    conditions: ["workspace"],
  },
  test: {
    globals: true,
    environment: "node",
    include: ["src/**/*.test.ts"],
    // 15s was a coin flip, not a timeout.
    //
    // Several tests in this suite spawn a Python interpreter and run a real
    // simulation through it. `gillespieBimolecularGolden` takes 11.5s ALONE
    // -- 76% of the old budget -- and under `--shard` contention, with
    // several workers spawning Python at once, the same work took long
    // enough to blow through it. The suite then reported a failed assertion
    // in a golden trajectory test, which reads exactly like a numerical
    // regression and is not one.
    //
    // A test that passes alone and fails in parallel is the worst failure
    // mode a suite has: it teaches people to re-run rather than
    // investigate, and the next real failure gets re-run too.
    //
    // 60s is deliberately generous rather than tuned to the current machine.
    // The purpose of this timeout is to bound a HANG, not to police
    // performance -- performance is what `/api/perf` is for. A budget set
    // close to the observed runtime turns every slow machine into a red
    // build about something that did not change.
    testTimeout: 60000,
    hookTimeout: 30000,
    // Recorded real BRENDA pages replace live fetches for the ECs they
    // cover (Tests/fixtures/recorded/README.md): five hexokinase tests
    // failed three CI runs on BRENDA returning 500, not on a defect.
    //
    // CATERVA_HTTP_RECORDED does the same for every other GET the runner
    // makes through Tests/http_retry.py: NCBI Taxonomy, UniProt and
    // PubChem, which one hexokinase Km lookup asks 15 times and which timed
    // these tests out in CI whenever one of them was slow. A request with
    // no recording still goes live. scripts/record_http_fixtures.py lists
    // the payloads these tests send and re-records them.
    //
    // CATERVA_RECORDED_ONLY makes both of those fail CLOSED for this suite.
    //
    // Replay fails open by design -- a request with no recording goes live --
    // and that is what let this suite reacquire a network dependency twice
    // without anyone deciding to. A test file starts sending a payload nobody
    // recorded, the suite keeps passing because the live answer agrees, and
    // the dependency surfaces months later as a 60 s timeout on a head whose
    // diff touched nothing the API server runs: five hexokinase tests on
    // 2026-09-28, and `gapClassification`'s MAP-kinase refusal on 2026-12-27,
    // both on a slow BRENDA and neither on a defect.
    //
    // With this set, a request that COULD have been recorded and was not
    // raises in the runner, naming the file to record, instead of asking the
    // network. It replays nothing extra and loosens no assertion: every
    // recorded request is answered exactly as it was. What changes is when a
    // new network dependency shows up -- on the day the payload is added, as
    // a message about a file in Tests/, rather than on the day a database is
    // slow. Where that message lands depends on the test: a value assertion
    // fails, a refusal assertion still passes and carries the remedy in the
    // refusal's stated reason (both measured; the README has the numbers).
    // Either way the request stays off the network, which is the part that
    // reddened the build. A request that may carry a credential is still
    // asked live, because it cannot be recorded (Tests/http_retry.py,
    // replay_key).
    //
    // Test configuration only. The product must never set any of the three
    // variables (Tests/test_recorded_env_is_test_only.py): a recorded answer
    // served to a user would be presented as the database's current one.
    //
    // CATERVA_SENTENCE_READER "off": resolveQuery reads an enzyme query with
    // compose's reader (src/lib/sentenceReader.ts, `python -m
    // caterva.compose.read`), which fetches BRENDA pages to make its ADR 0182
    // choices. The suites about something else read the query with the
    // API's older reader instead, as when the reader is unavailable; the
    // suites about the reading (sentenceReading.test.ts) set a stand-in
    // script per test, and caterva/tests/test_compose_read.py pins the
    // reader itself, offline.
    env: {
      CATERVA_SENTENCE_READER: "off",
      CATERVA_BRENDA_RECORDED: path.resolve(__dirname, "../../../Tests/fixtures/recorded"),
      CATERVA_HTTP_RECORDED: path.resolve(__dirname, "../../../Tests/fixtures/recorded/http"),
      CATERVA_RECORDED_ONLY: "1",
    },
    clearMocks: true,
    restoreMocks: true,
  },
});
