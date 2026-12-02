import { GlassCard } from "@/components/glass-card";
import type { AssessResponse } from "@/lib/api/client";
import { getFeatureLabel } from "@/lib/featureLabels";
import { formatPercent } from "@/lib/format";

export function ShapPlaceholder({ factors }: { factors: AssessResponse["shap_top5"] }) {
  return (
    <GlassCard className="min-h-64 p-5 sm:p-6">
      <p className="text-sm font-medium text-white">Why this score</p>
      <p className="mt-1 text-sm text-muted-foreground">Explanation details are being prepared for Day 2.</p>
      {factors.length > 0 && (
        <ul className="mt-5 space-y-3">
          {factors.map((factor, index) => (
            <li key={`${factor.feature}-${index}`} className="flex items-center justify-between gap-4 text-sm">
              <span className="text-slate-200">{getFeatureLabel(factor.feature)}</span>
              <span className="shrink-0 text-muted-foreground tabular-nums">
                {formatPercent(factor.impact)}
              </span>
            </li>
          ))}
        </ul>
      )}
    </GlassCard>
  );
}
