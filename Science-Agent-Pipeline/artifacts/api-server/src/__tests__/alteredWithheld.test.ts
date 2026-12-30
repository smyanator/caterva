import request from "supertest";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { RunSimulationBody } from "@workspace/api-zod";

import * as queryResolver from "../lib/queryResolver";
import { resolveKineticValue } from "../lib/scienceAgent";
import type { RequiredParametersMissingError } from "../lib/provenance";
import { normalizeQuery } from "../routes/simulate";

/**
 * ADR 0184: a value BRENDA has only for an altered enzyme (tagged, truncated,
 * a named variant) is refused, the refusal lists the values and names the
 * opt-in, and the opt-in reaches every lookup the query makes. What counts as
 * altered is the Python resolver's (`Tests/test_altered_withheld.py`).
 */

const TAGGED = "0.0331 mM: a tagged construct ('His-tagged') (BRENDA ref 739793)";
const MISS = { found: false, literatureCandidates: [], logs: [] };
const NOT_FOUND = { ...MISS, source: "not_found" };

vi.mock("../lib/scienceAgent", async (importOriginal) => {
  const original = await importOriginal<typeof import("../lib/scienceAgent")>();
  return { ...original, resolveKineticValue: vi.fn(async () => ({ found: false, source: "not_found", literatureCandidates: [], logs: [] })) };
});

const QUERY =
  "simulate michaelis menten of lactate dehydrogenase on lactate in Mus musculus vmax=5 s0=10 end=10 points=51";
const BRIDGED =
  "simulate michaelis menten of lactate dehydrogenase on lactate in Mus musculus with 50 nM enzyme km=1 s0=10 end=10 points=51";

beforeEach(() => vi.mocked(resolveKineticValue).mockClear());
afterEach(() => vi.restoreAllMocks());

async function refusal(answer: unknown, query = QUERY, options = {}) {
  vi.mocked(resolveKineticValue).mockResolvedValueOnce(answer as never);
  try {
    await queryResolver.resolveQuery(query, options);
  } catch (err) {
    return err as RequiredParametersMissingError;
  }
  throw new Error("expected resolveQuery to refuse, but it returned");
}

const asked = () => vi.mocked(resolveKineticValue).mock.calls.map(([entities]) => entities);

describe("a value of an altered enzyme only", () => {
  it("is refused, listed, and the opt-in named", async () => {
    const err = await refusal({ ...MISS, source: "altered_withheld", alteredValuesAvailable: [TAGGED] });
    expect(err.name).toBe("RequiredParametersMissingError");
    expect(err.missing).toContain("km");
    expect(err.message).toContain(TAGGED);
    expect(err.message).toContain("allowAltered");
    expect(err.message).not.toContain("could not be resolved from literature");
  });

  it("names the first six of many and counts the rest", async () => {
    const many = Array.from({ length: 9 }, (_, i) => `${i + 1} mM: a tagged construct (BRENDA ref ${i + 1})`);
    const err = await refusal({ ...MISS, source: "altered_withheld", alteredValuesAvailable: many });
    expect(err.message).toContain("6 mM: a tagged construct (BRENDA ref 6); and 3 more");
    expect(err.message).not.toContain("BRENDA ref 7)");
  });

  it("prints no undefined for a runner that names none", async () => {
    const err = await refusal({ ...MISS, source: "altered_withheld" });
    expect(err.message).toContain("unnamed");
    expect(err.message).not.toContain("undefined");
  });

  it("explains a Vmax that was not bridged from an altered enzyme's kcat", async () => {
    const err = await refusal({ ...MISS, source: "altered_withheld", alteredValuesAvailable: ["12 1/s: a fusion protein (BRENDA ref 4)"] }, BRIDGED);
    expect(err.message).toContain("12 1/s: a fusion protein (BRENDA ref 4)");
    expect(err.message).toContain("allowAltered");
  });
});

describe("another organism whose rows are all of an altered enzyme", () => {
  const withheld = (organisms: string[], altered: string[]) => ({
    ...MISS, source: "cross_species_withheld", crossSpeciesOrganismsAvailable: organisms, crossSpeciesAlteredOnly: altered,
  });

  it("is not offered through allowCrossSpecies alone", async () => {
    const err = await refusal(withheld(["Homo sapiens"], ["Homo sapiens"]));
    expect(err.message).toContain("allowCrossSpecies alone would not fill it");
    expect(err.message).toContain("allowCrossSpecies and allowAltered");
  });

  it("is labelled beside one that is offered", async () => {
    const err = await refusal(withheld(["Homo sapiens", "Sus scrofa"], ["Homo sapiens"]));
    expect(err.message).toContain("Sus scrofa (rows of an altered enzyme only, withheld: Homo sapiens)");
  });
});

describe("the opt-in", () => {
  it("reaches the Km lookup, and is off when not sent", async () => {
    await refusal(NOT_FOUND, QUERY, { allowAltered: true });
    expect(asked().every((e) => e.allowAltered === true)).toBe(true);
    expect(asked().length).toBeGreaterThan(0);
    vi.mocked(resolveKineticValue).mockClear();
    await refusal(NOT_FOUND, QUERY);
    expect(asked().some((e) => e.allowAltered === true)).toBe(false);
  });

  it("reaches the kcat lookup that Vmax is bridged from", async () => {
    await refusal(NOT_FOUND, BRIDGED, { allowAltered: true });
    const kcat = asked().filter((e) => e.quantity === "kcat");
    expect(kcat.length).toBeGreaterThan(0);
    expect(kcat.every((e) => e.allowAltered === true)).toBe(true);
  });

  it("is a boolean of the request, kept by the schema", () => {
    expect(RunSimulationBody.parse({ query: QUERY, allowAltered: true }).allowAltered).toBe(true);
    expect(RunSimulationBody.parse({ query: QUERY }).allowAltered).not.toBe(true);
    expect(RunSimulationBody.safeParse({ query: QUERY, allowAltered: "true" }).success).toBe(false);
  });

  it("does not share a cached answer with a query that did not opt in", () => {
    const keys = [
      normalizeQuery(QUERY),
      normalizeQuery(QUERY, false, false, undefined, true),
      normalizeQuery(QUERY, false, true),
      normalizeQuery(QUERY, false, true, undefined, true),
      normalizeQuery(QUERY, true, false, undefined, true),
    ];
    expect(new Set(keys).size).toBe(keys.length);
  });

  it("reaches resolveQuery from an HTTP body", async () => {
    const spy = vi.spyOn(queryResolver, "resolveQuery").mockRejectedValue(new Error("stopped: the call is what is tested"));
    const { default: app } = await import("../app");
    const sent = async (body: Record<string, unknown>) => {
      await request(app).post("/api/simulate").send(body);
      await vi.waitFor(() => expect(spy).toHaveBeenCalled());
      const options = spy.mock.calls.at(-1)?.[1];
      spy.mockClear();
      return options;
    };
    expect((await sent({ query: `${QUERY} opted in`, allowAltered: true }))?.allowAltered).toBe(true);
    const variants = await sent({ query: `${QUERY} variants only`, allowVariants: true });
    expect(variants?.allowVariants).toBe(true);
    expect(variants?.allowAltered).not.toBe(true);
  });
});
