import { describe, expect, it } from "vitest";

import { getExplanation } from "./explain";

describe("getExplanation", () => {
  it("sorts factors by absolute impact and identifies the strongest risk raiser", () => {
    const explanation = getExplanation([
      { feature: "small_positive", impact: 2 },
      { feature: "largest_negative", impact: -9 },
      { feature: "largest_positive", impact: 5 },
    ]);

    expect(explanation.sortedFactors.map(({ feature }) => feature)).toEqual([
      "largest_negative",
      "largest_positive",
      "small_positive",
    ]);
    expect(explanation.topRiskRaiser).toEqual({ feature: "largest_positive", impact: 5 });
  });

  it("returns no factors for an empty or missing list", () => {
    expect(getExplanation([])).toEqual({ sortedFactors: [], topRiskRaiser: null });
    expect(getExplanation(undefined)).toEqual({ sortedFactors: [], topRiskRaiser: null });
  });

  it("keeps an all-negative list sorted and reports no risk-raising factor", () => {
    const explanation = getExplanation([
      { feature: "small_drop", impact: -1.5 },
      { feature: "large_drop", impact: -7 },
    ]);

    expect(explanation.sortedFactors.map(({ feature }) => feature)).toEqual([
      "large_drop",
      "small_drop",
    ]);
    expect(explanation.topRiskRaiser).toBeNull();
  });
});
