import type { AnalyticsResponse } from "@/lib/api/client";

export type ImpactAnalytics = AnalyticsResponse<"impact">;

export type ImpactSummary = {
  breachesAvoided: number;
  estimatedPenaltySaved: number;
  assumedPenaltyPerBreach: number;
};

/** Recomputes savings from the before/after breach counts and the editable assumption. */
export function calculateImpact(
  data: Pick<ImpactAnalytics, "breaches_before" | "breaches_after">,
  assumedPenaltyPerBreach: number,
): ImpactSummary {
  if (!Number.isFinite(assumedPenaltyPerBreach) || assumedPenaltyPerBreach < 0) {
    throw new RangeError("Assumed penalty per breach must be a non-negative number.");
  }

  const breachesAvoided = data.breaches_before - data.breaches_after;
  return {
    breachesAvoided,
    estimatedPenaltySaved: breachesAvoided * assumedPenaltyPerBreach,
    assumedPenaltyPerBreach,
  };
}
