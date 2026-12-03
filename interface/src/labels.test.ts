import { describe, expect, it } from "vitest";
import { OUTCOME, outcomeOf, tally } from "./labels";
import type { Claim } from "./types";

function claim(fields: Partial<Claim>): Claim {
  return {
    claim_id: "c",
    text: "t",
    verdict: "neutral",
    decision: "unverified",
    rationale: "r",
    consulted_unit_ids: [],
    ...fields,
  };
}

describe("outcomeOf", () => {
  it("separates a sentence with nothing to check from one that lacks support", () => {
    expect(outcomeOf(claim({ checkable: false }))).toBe("nao-verificavel");
    expect(outcomeOf(claim({ checkable: true }))).toBe("sem-apoio");
  });

  it("keeps the two decisive outcomes", () => {
    expect(outcomeOf(claim({ decision: "verified", verdict: "supported" }))).toBe("confere");
    expect(outcomeOf(claim({ decision: "blocked", verdict: "contradicted" }))).toBe("contradiz");
  });

  it("gives every outcome a label and a meaning in words", () => {
    for (const style of Object.values(OUTCOME)) {
      expect(style.label.length).toBeGreaterThan(3);
      expect(style.meaning.length).toBeGreaterThan(10);
    }
  });
});

describe("tally", () => {
  it("counts confirmations among the sentences that assert a measurement", () => {
    const claims = [
      claim({ decision: "verified", verdict: "supported" }),
      claim({ checkable: false }),
      claim({ checkable: false }),
      claim({ decision: "blocked", verdict: "contradicted" }),
    ];

    expect(tally(claims)).toEqual({
      measured: 2,
      measuredConfirmed: 1,
      notMeasured: 2,
      removed: 1,
    });
  });
});
