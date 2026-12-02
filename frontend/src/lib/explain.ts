import type { AssessResponse } from "@/lib/api/client";

export type ExplanationFactor = AssessResponse["shap_top5"][number];

export function getExplanation(factors?: readonly ExplanationFactor[] | null) {
  const sortedFactors = [...(factors ?? [])].sort(
    (left, right) => Math.abs(right.impact) - Math.abs(left.impact),
  );
  const topRiskRaiser = sortedFactors
    .filter((factor) => factor.impact > 0)
    .reduce<ExplanationFactor | null>(
      (top, factor) => (top === null || factor.impact > top.impact ? factor : top),
      null,
    );

  return { sortedFactors, topRiskRaiser };
}

export function formatImpact(value: number): string {
  return value.toLocaleString(undefined, {
    maximumFractionDigits: 2,
    signDisplay: "always",
  });
}
