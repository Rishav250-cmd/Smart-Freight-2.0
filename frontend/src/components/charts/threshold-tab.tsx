"use client";

import { useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { ChartCard } from "@/components/charts/chart-card";
import { DataSourceBadge } from "@/components/charts/data-source-badge";
import { InfoNote } from "@/components/charts/info-note";
import { Slider } from "@/components/ui/slider";
import { Button } from "@/components/ui/button";
import { GlassCard } from "@/components/glass-card";
import { useAnalytics } from "@/lib/api/hooks";
import { chartTheme } from "@/lib/chartTheme";
import { getThresholdView } from "@/lib/threshold";

const cardTitle = "Threshold performance";
const cardSubtitle = "Compare predicted delay risk scores by delivery outcome and tune the decision threshold.";

function formatPercent(value: number) {
  return `${(value * 100).toFixed(1)}%`;
}

function KpiCard({ label, value, detail }: { label: string; value: string; detail?: string }) {
  return (
    <GlassCard className="p-4 sm:p-5">
      <p className="text-xs font-medium text-muted-foreground">{label}</p>
      <p className="mt-2 text-2xl font-semibold tracking-tight text-foreground">{value}</p>
      {detail ? <p className="mt-1 text-xs text-muted-foreground">{detail}</p> : null}
    </GlassCard>
  );
}

export function ThresholdTab() {
  const analytics = useAnalytics("threshold");
  const [requestedThreshold, setRequestedThreshold] = useState(0.5);

  if (analytics.isPending) {
    return <ChartCard state="loading" subtitle={cardSubtitle} title={cardTitle} />;
  }

  if (analytics.isError) {
    return (
      <ChartCard
        errorSlot={<p>{analytics.error.message || "The threshold analytics data could not be loaded."}</p>}
        state="error"
        subtitle={cardSubtitle}
        title={cardTitle}
      />
    );
  }

  const result = analytics.data;
  const view = getThresholdView(result.data, requestedThreshold);
  if (!view || view.totalShipments === 0) {
    return (
      <ChartCard
        emptySlot={<p>The threshold response does not contain any shipments to chart.</p>}
        state="empty"
        subtitle={cardSubtitle}
        title={cardTitle}
      />
    );
  }

  const threshold = view.selected.threshold;

  return (
    <div className="space-y-5">
      <ChartCard
        badge={<DataSourceBadge source={result.source} />}
        subtitle={cardSubtitle}
        title={cardTitle}
      >
        <div className="h-72 w-full sm:h-80" role="img" aria-label="Predicted risk score histogram for late and on-time shipments">
          <ResponsiveContainer height="100%" width="100%">
            <BarChart data={view.histogram} margin={{ top: 18, right: 12, bottom: 12, left: -8 }}>
              <CartesianGrid stroke={chartTheme.colors.grid} strokeDasharray="3 6" vertical={false} />
              <XAxis
                axisLine={{ stroke: chartTheme.colors.grid }}
                dataKey="risk"
                domain={[0, 1]}
                tick={{ fill: chartTheme.colors.muted, fontSize: 12 }}
                tickFormatter={(value: number) => `${Math.round(value * 100)}%`}
                tickLine={false}
                type="number"
              />
              <YAxis
                axisLine={false}
                tick={{ fill: chartTheme.colors.muted, fontSize: 12 }}
                tickLine={false}
                width={48}
              />
              <Tooltip
                contentStyle={chartTheme.tooltip.contentStyle}
                cursor={chartTheme.tooltip.cursor}
                itemStyle={chartTheme.tooltip.itemStyle}
                labelFormatter={(value) => `Risk score bin: ${formatPercent(Number(value))}`}
                labelStyle={chartTheme.tooltip.labelStyle}
              />
              <Legend
                formatter={(value) => <span className="text-xs text-slate-300">{value}</span>}
                verticalAlign="bottom"
              />
              <Bar dataKey="onTime" fill={chartTheme.colors.primary} name="On-time" stackId="shipments" />
              <Bar dataKey="late" fill={chartTheme.status.critical} name="Late" stackId="shipments" />
              <ReferenceLine
                label={{
                  fill: chartTheme.status.caution,
                  fontSize: 11,
                  position: "insideTopRight",
                  value: `Threshold ${formatPercent(threshold)}`,
                }}
                stroke={chartTheme.status.caution}
                strokeDasharray="5 4"
                strokeWidth={2}
                x={threshold}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="mt-7 space-y-5 border-t border-white/10 pt-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-sm font-medium text-foreground">Decision threshold</p>
              <p className="mt-1 text-xs text-muted-foreground">
                Current: <span className="font-semibold text-foreground">{formatPercent(threshold)}</span>
              </p>
            </div>
            <Button
              className="border-status-caution/30 bg-status-caution/10 text-status-caution hover:bg-status-caution/15"
              onClick={() => setRequestedThreshold(view.best.threshold)}
              size="sm"
              variant="outline"
            >
              Jump to best F1
            </Button>
          </div>

          <div className="relative px-2 pt-5">
            <div
              aria-hidden="true"
              className="absolute top-0 -translate-x-1/2 text-center text-[10px] font-medium text-status-caution"
              style={{ left: `${view.bestPosition}%` }}
            >
              Best F1
              <span className="mx-auto mt-1 block h-2 w-px bg-status-caution" />
            </div>
            <Slider
              aria-label="Delay risk threshold"
              disabled={view.sliderDisabled}
              max={view.sliderMax}
              min={view.sliderMin}
              onValueChange={(value) => {
                const nextView = getThresholdView(result.data, value);
                if (nextView) setRequestedThreshold(nextView.selected.threshold);
              }}
              step={view.sliderStep}
              value={threshold}
            />
            <div className="mt-2 flex justify-between text-[11px] text-muted-foreground">
              <span>{formatPercent(view.min)}</span>
              <span>{formatPercent(view.max)}</span>
            </div>
          </div>
        </div>
      </ChartCard>

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard label="Precision" value={formatPercent(view.selected.precision)} />
        <KpiCard label="Recall" value={formatPercent(view.selected.recall)} />
        <KpiCard label="F1 score" value={formatPercent(view.selected.f1)} />
        <KpiCard
          detail={`${formatPercent(view.flaggedPercent)} of ${view.totalShipments.toLocaleString()} shipments`}
          label="Flagged shipments"
          value={view.selected.flagged.toLocaleString()}
        />
      </div>

      <InfoNote>Lower threshold flags more shipments (higher recall, lower precision).</InfoNote>
    </div>
  );
}
