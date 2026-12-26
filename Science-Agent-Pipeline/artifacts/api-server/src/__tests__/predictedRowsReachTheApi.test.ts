/**
 * When every row BRENDA has for the organism and compound was predicted, not
 * measured, the 422 says so (ADR 0183's round, 2026-12-26). "Not found" alone
 * sends the reader to a page that does have a row.
 *
 * aPredictionIsNotAMeasurement.test.ts asserts the sentence the provenance
 * builder makes; this one goes through `resolveQuery`, so it also covers the
 * runner field reaching that builder at all. The field is
 * `predictedValues` since the two branches that added it were merged
 * (ADR 0184).
 */
import { describe, expect, it, vi } from "vitest";

import { RequiredParametersMissingError } from "../lib/provenance";
import { resolveQuery } from "../lib/queryResolver";

const state: { km: Record<string, unknown> } = { km: {} };

vi.mock("../lib/scienceAgent", async (importOriginal) => ({
  ...(await importOriginal<typeof import("../lib/scienceAgent")>()),
  resolveKineticValue: vi.fn(async () => state.km),
}));

async function kmNote(result: Record<string, unknown>): Promise<string> {
  state.km = { found: false, source: "not_found", literatureCandidates: [], logs: [], ...result };
  try {
    await resolveQuery("simulate Michaelis-Menten kinetics of tyrosinase with substrate L-Dopa in mouse s0=1 end=10 points=51");
  } catch (err) {
    if (err instanceof RequiredParametersMissingError) return err.details["km"] ?? "";
    throw err;
  }
  throw new Error("the query resolved; it should have stopped for km");
}

describe("a Km whose every row was predicted", () => {
  it("names the rows and says they were not measured", async () => {
    const note = await kmNote({ predictedValues: ['0.5 mM (BRENDA ref 700001, "predicted")'] });
    expect(note).toContain('0.5 mM (BRENDA ref 700001, "predicted")');
    expect(note).toContain("predicted (computed) value, not a measurement");
  });

  it("says nothing of it otherwise", async () => {
    expect(await kmNote({ predictedValues: [] })).not.toContain("predicted (computed) value");
  });
});
