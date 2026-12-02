import { describe, expect, it } from "vitest";

import { analyticsSchemas } from "./api/analyticsSchemas";
import { calculateImpact, type ImpactAnalytics } from "./impact";

const impactData: Pick<ImpactAnalytics, "breaches_before" | "breaches_after"> = {
  breaches_before: 42,
  breaches_after: 29,
};

describe("calculateImpact", () => {
  it("returns zero breaches and savings when no breaches were avoided", () => {
    expect(
      calculateImpact({ breaches_before: 12, breaches_after: 12 }, 12_500),
    ).toMatchObject({ breachesAvoided: 0, estimatedPenaltySaved: 0 });
  });

  it("recomputes estimated savings when the penalty assumption changes", () => {
    expect(calculateImpact(impactData, 12_500)).toMatchObject({
      breachesAvoided: 13,
      estimatedPenaltySaved: 162_500,
    });
    expect(calculateImpact(impactData, 20_000).estimatedPenaltySaved).toBe(260_000);
  });

  it("rejects a negative penalty assumption", () => {
    expect(() => calculateImpact(impactData, -1)).toThrow(RangeError);
  });
});

describe("impact simulation flag", () => {
  const payload = {
    assumed_penalty_per_breach: 12_500,
    breaches_before: 42,
    breaches_after: 29,
    saved: 162_500,
  };

  it("accepts false or missing simulation flags so the UI can retain its Simulation badge", () => {
    expect(analyticsSchemas.impact.safeParse({ ...payload, is_simulation: false }).success).toBe(true);
    expect(analyticsSchemas.impact.safeParse(payload).success).toBe(true);
  });
});
