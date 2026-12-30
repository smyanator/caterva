/**
 * A not_found that found only predictions says so (ADR 0183).
 *
 * THE MEASUREMENT
 * ---------------
 * A held-out BRENDA sample asked for the kcat of the rabbit Na+/K+-ATPase
 * (EC 7.2.2.13) for K+. BRENDA's only two rows are
 *
 *     predicted, in the presence of 5.6 mM external K+   (ref 675720)
 *     predicted, in the presence of 15 mM external K+    (ref 675720)
 *
 * and the answer was `not_found` with the plain message — which reads as
 * "nobody has measured this", and what happened is that somebody computed
 * it. The resolver now names those rows (`predictedValues`); this is the
 * sentence the API builds from them.
 */

import { describe, expect, it } from "vitest";

import { buildUnresolvedKineticProvenanceForTest as build } from "../lib/queryResolver";

const PREDICTED = [
  '2 1/s (BRENDA ref 675720, "predicted")',
  '3 1/s (BRENDA ref 675720, "predicted")',
];

const predictedOnly = (rows: string[] | undefined) =>
  build(
    // The 13th argument is `alteredOnly` since ADR 0184; `predictedValues`
    // is the 14th.
    "kcat", "not_found", undefined, undefined, [], undefined, undefined,
    undefined, undefined, undefined, undefined, undefined, undefined, rows,
  );

describe("a refusal that found only predicted rows", () => {
  it("names the rows and their reference", () => {
    const provenance = predictedOnly(PREDICTED);
    expect(provenance.note).toContain("675720");
    expect(provenance.note).toContain("predicted (computed) value");
  });

  it("does not read as an enzyme nobody measured", () => {
    const provenance = predictedOnly(PREDICTED);
    expect(provenance.note).not.toContain("Could not resolve a real KCAT value");
  });

  it("still uses the default, and says it is one", () => {
    const provenance = predictedOnly(PREDICTED);
    expect(provenance.origin).toBe("default");
    expect(provenance.unresolvedReason).toBe("not_found");
    expect(provenance.note).toContain("using default KCAT");
  });

  it("keeps the plain message when no predicted row was found", () => {
    expect(predictedOnly([]).note).toContain("Could not resolve a real KCAT value");
    expect(predictedOnly(undefined).note).toContain("Could not resolve a real KCAT value");
  });
});
