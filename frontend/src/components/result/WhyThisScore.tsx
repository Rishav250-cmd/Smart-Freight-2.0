import { GlassCard } from "@/components/glass-card";
import type { AssessResponse } from "@/lib/api/client";
import { getFeatureLabel } from "@/lib/featureLabels";
import { getExplanation, formatImpact } from "@/lib/explain";

type WhyThisScoreProps = {
  factors?: AssessResponse["shap_top5"] | null;
};

export function WhyThisScore({ factors }: WhyThisScoreProps) {
  const { sortedFactors, topRiskRaiser } = getExplanation(factors);
  const maxAbsoluteImpact = Math.max(0, ...sortedFactors.map((factor) => Math.abs(factor.impact)));

  return (
    <GlassCard className="min-h-64 p-5 sm:p-6">
      <h2 className="text-lg font-medium text-white">Why this score</h2>
      {sortedFactors.length === 0 ? (
        <p className="mt-4 text-sm text-muted-foreground" role="status">
          Explanation unavailable for this assessment
        </p>
      ) : (
        <>
          <p className="mt-1 text-sm text-muted-foreground">
            {topRiskRaiser
              ? `Top risk-raising factor: ${getFeatureLabel(topRiskRaiser.feature)}.`
              : "No listed factor raises this score."}
          </p>

          <ul aria-label="Feature influence on the score" className="mt-5 space-y-4">
            {sortedFactors.map((factor, index) => {
              const width = Math.max(
                2,
                maxAbsoluteImpact === 0 ? 0 : (Math.abs(factor.impact) / maxAbsoluteImpact) * 100,
              );
              const isRiskRaising = factor.impact > 0;

              return (
                <li key={`${factor.feature}-${index}`}>
                  <div className="mb-1.5 flex items-baseline justify-between gap-3 text-sm">
                    <span className="text-slate-200">{getFeatureLabel(factor.feature)}</span>
                    <span className="shrink-0 font-medium tabular-nums text-foreground">
                      {formatImpact(factor.impact)}
                    </span>
                  </div>
                  <div
                    aria-label={`${getFeatureLabel(factor.feature)} ${isRiskRaising ? "raises" : factor.impact < 0 ? "lowers" : "does not change"} the score by ${formatImpact(factor.impact)} model output units`}
                    className="relative grid h-4 grid-cols-2 items-center"
                    role="img"
                  >
                    <span aria-hidden="true" className="absolute inset-y-0 left-1/2 border-l border-white/30" />
                    {isRiskRaising ? (
                      <span className="col-start-2 h-2.5 rounded-r-sm bg-status-critical" style={{ width: `${width}%` }} />
                    ) : factor.impact < 0 ? (
                      <span className="col-start-1 col-end-2 h-2.5 justify-self-end rounded-l-sm bg-status-stable" style={{ width: `${width}%` }} />
                    ) : (
                      <span className="col-start-2 h-2.5 w-0" />
                    )}
                  </div>
                </li>
              );
            })}
          </ul>

          <p className="mt-4 text-xs leading-5 text-muted-foreground">
            Bars show relative influence on this score, not percentage points.
          </p>
        </>
      )}
    </GlassCard>
  );
}
