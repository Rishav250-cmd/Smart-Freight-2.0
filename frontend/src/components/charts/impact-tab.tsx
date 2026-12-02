"use client";

import { useState } from "react";
import { FlaskConical } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { ChartCard } from "@/components/charts/chart-card";
import { DataSourceBadge } from "@/components/charts/data-source-badge";
import { InfoNote } from "@/components/charts/info-note";
import { Badge } from "@/components/ui/badge";
import { GlassCard } from "@/components/glass-card";
import { useAnalytics } from "@/lib/api/hooks";
import { chartTheme } from "@/lib/chartTheme";
import { formatINR } from "@/lib/format";
import { calculateImpact } from "@/lib/impact";

const cardTitle = "SLA breach impact";
const cardSubtitle = "Compare baseline breaches with the estimated outcome after intervention.";

function SimulationBadge() {
  return (
    <Badge className="gap-1.5 border-status-caution/50 bg-status-caution/15 px-3 py-1 text-xs font-semibold tracking-wide text-status-caution uppercase">
      <FlaskConical aria-hidden="true" className="size-3.5" />
      Simulation
    </Badge>
  );
}

function ImpactKpi({ label, value, detail }: { label: string; value: string; detail?: string }) {
  return (
    <GlassCard className="p-4 sm:p-5">
      <p className="text-xs font-medium text-muted-foreground">{label}</p>
      <p className="mt-2 text-2xl font-semibold tracking-tight text-foreground">{value}</p>
      {detail ? <p className="mt-1 text-xs text-muted-foreground">{detail}</p> : null}
    </GlassCard>
  );
}

export function ImpactTab() {
  const analytics = useAnalytics("impact");
  const [penaltyDraft, setPenaltyDraft] = useState<string | null>(null);

  if (analytics.isPending) {
    return <ChartCard badge={<SimulationBadge />} state="loading" subtitle={cardSubtitle} title={cardTitle} />;
  }

  if (analytics.isError) {
    return (
      <ChartCard
        badge={<SimulationBadge />}
        errorSlot={<p>{analytics.error.message || "The impact analytics data could not be loaded."}</p>}
        state="error"
        subtitle={cardSubtitle}
        title={cardTitle}
      />
    );
  }

  const data = analytics.data.data;
  const badge = (
    <div className="flex items-center gap-2">
      <SimulationBadge />
      <DataSourceBadge source={analytics.data.source} />
    </div>
  );
  const penaltyInput = penaltyDraft === null ? String(data.assumed_penalty_per_breach) : penaltyDraft;
  const parsedPenalty = penaltyInput.trim() === "" ? null : Number(penaltyInput);
  const validPenalty =
    parsedPenalty !== null && Number.isFinite(parsedPenalty) && parsedPenalty >= 0
      ? parsedPenalty
      : null;
  const summary = validPenalty === null ? null : calculateImpact(data, validPenalty);

  return (
    <div className="space-y-5">
      <ChartCard badge={badge} subtitle={cardSubtitle} title={cardTitle}>
        <div className="h-72 w-full sm:h-80" role="img" aria-label="SLA breaches before and after the simulated intervention">
          <ResponsiveContainer height="100%" width="100%">
            <BarChart
              data={[
                { label: "Before", breaches: data.breaches_before },
                { label: "After", breaches: data.breaches_after },
              ]}
              margin={{ top: 12, right: 16, bottom: 8, left: -8 }}
            >
              <CartesianGrid stroke={chartTheme.colors.grid} strokeDasharray="3 6" vertical={false} />
              <XAxis
                axisLine={{ stroke: chartTheme.colors.grid }}
                dataKey="label"
                tick={{ fill: chartTheme.colors.muted, fontSize: 12 }}
                tickLine={false}
              />
              <YAxis
                allowDecimals={false}
                axisLine={false}
                tick={{ fill: chartTheme.colors.muted, fontSize: 12 }}
                tickLine={false}
                width={48}
              />
              <Tooltip
                contentStyle={chartTheme.tooltip.contentStyle}
                cursor={chartTheme.tooltip.cursor}
                itemStyle={chartTheme.tooltip.itemStyle}
                labelStyle={chartTheme.tooltip.labelStyle}
              />
              <Bar dataKey="breaches" name="SLA breaches" radius={[8, 8, 0, 0]}>
                <Cell fill={chartTheme.status.critical} />
                <Cell fill={chartTheme.status.stable} />
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="mt-5 rounded-xl border border-white/10 bg-white/[0.035] p-4 sm:p-5">
          <div className="max-w-sm space-y-2">
            <label className="text-sm font-medium text-foreground" htmlFor="assumed-penalty">
              Assumed penalty per breach (INR)
            </label>
            <input
              aria-describedby="assumed-penalty-help"
              className="h-10 w-full rounded-lg border border-white/15 bg-slate-950/40 px-3 text-sm text-foreground outline-none transition focus-visible:border-primary/60 focus-visible:ring-2 focus-visible:ring-primary/20"
              id="assumed-penalty"
              min="0"
              onChange={(event) => {
                const value = event.currentTarget.value;
                if (value === "" || (Number.isFinite(Number(value)) && Number(value) >= 0)) {
                  setPenaltyDraft(value);
                }
              }}
              step="any"
              type="number"
              value={penaltyInput}
            />
            <p className="text-xs leading-5 text-muted-foreground" id="assumed-penalty-help">
              Assumption only. Change this amount to recalculate the estimated penalty saved.
            </p>
          </div>
        </div>
      </ChartCard>

      <div className="grid gap-3 sm:grid-cols-2">
        <ImpactKpi
          detail={`${data.breaches_before.toLocaleString()} before − ${data.breaches_after.toLocaleString()} after`}
          label="Breaches avoided"
          value={summary ? summary.breachesAvoided.toLocaleString() : "—"}
        />
        <ImpactKpi
          detail={
            summary
              ? `${formatINR(summary.assumedPenaltyPerBreach)} assumed per avoided breach`
              : "Enter a non-negative penalty to update this estimate."
          }
          label="Estimated penalty saved"
          value={summary ? formatINR(summary.estimatedPenaltySaved) : "—"}
        />
      </div>

      <InfoNote>
        Simulated on held-out test data: flagged shipments assumed upgraded to a faster shipping mode. Not a measured result.
      </InfoNote>
      {data.is_simulation !== true ? (
        <p className="text-xs text-status-caution" role="status">
          The API did not confirm is_simulation as true; the Simulation badge is still shown for this estimate.
        </p>
      ) : null}
    </div>
  );
}
