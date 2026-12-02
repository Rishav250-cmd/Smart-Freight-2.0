"use client";

import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { ChartCard } from "@/components/charts/chart-card";
import { DataSourceBadge } from "@/components/charts/data-source-badge";
import { InfoNote } from "@/components/charts/info-note";
import { GlassCard } from "@/components/glass-card";
import { useAnalytics } from "@/lib/api/hooks";
import { chartTheme } from "@/lib/chartTheme";
import { formatPercent } from "@/lib/format";
import { getCalibrationView } from "@/lib/calibration";

const cardTitle = "Model calibration";
const cardSubtitle = "Observed late-delivery frequency compared with predicted probability.";

function formatProbability(value: number) {
  return formatPercent(value * 100);
}

export function CalibrationTab() {
  const analytics = useAnalytics("calibration");

  if (analytics.isPending) {
    return <ChartCard state="loading" subtitle={cardSubtitle} title={cardTitle} />;
  }

  if (analytics.isError) {
    return (
      <ChartCard
        errorSlot={<p>{analytics.error.message || "The calibration data could not be loaded."}</p>}
        state="error"
        subtitle={cardSubtitle}
        title={cardTitle}
      />
    );
  }

  const result = analytics.data;
  const view = getCalibrationView(result.data);
  if (!view) {
    return (
      <ChartCard
        emptySlot={<p>The calibration response does not contain any probability bins.</p>}
        state="empty"
        subtitle={cardSubtitle}
        title={cardTitle}
      />
    );
  }

  return (
    <div className="space-y-5">
      <ChartCard
        badge={<DataSourceBadge source={result.source} />}
        subtitle={cardSubtitle}
        title={cardTitle}
      >
        <div className="h-72 w-full sm:h-96" role="img" aria-label="Calibration curve with a perfect-calibration diagonal">
          <ResponsiveContainer height="100%" width="100%">
            <LineChart data={view.points} margin={{ top: 24, right: 20, bottom: 12, left: 4 }}>
              <CartesianGrid stroke={chartTheme.colors.grid} strokeDasharray="3 6" />
              <XAxis
                axisLine={{ stroke: chartTheme.colors.grid }}
                dataKey="meanPredicted"
                domain={[0, 1]}
                tick={{ fill: chartTheme.colors.muted, fontSize: 12 }}
                tickFormatter={formatProbability}
                tickLine={false}
                type="number"
              />
              <YAxis
                axisLine={false}
                dataKey="fractionPositive"
                domain={[0, 1]}
                tick={{ fill: chartTheme.colors.muted, fontSize: 12 }}
                tickFormatter={formatProbability}
                tickLine={false}
                width={54}
              />
              <Tooltip
                contentStyle={chartTheme.tooltip.contentStyle}
                cursor={chartTheme.tooltip.cursor}
                formatter={(value) => formatProbability(Number(value))}
                itemStyle={chartTheme.tooltip.itemStyle}
                labelFormatter={(value) => `Mean predicted: ${formatProbability(Number(value))}`}
                labelStyle={chartTheme.tooltip.labelStyle}
              />
              <ReferenceLine
                label={{
                  fill: chartTheme.colors.muted,
                  fontSize: 11,
                  position: "insideTopLeft",
                  value: "Perfect calibration",
                }}
                segment={[
                  { x: 0, y: 0 },
                  { x: 1, y: 1 },
                ]}
                stroke={chartTheme.colors.muted}
                strokeDasharray="6 5"
                strokeWidth={1.5}
              />
              <Line
                activeDot={{ r: 6, stroke: chartTheme.colors.background, strokeWidth: 2 }}
                dataKey="fractionPositive"
                dot={{ r: 4, fill: chartTheme.colors.primary, strokeWidth: 0 }}
                isAnimationActive={false}
                name="Observed late rate"
                stroke={chartTheme.colors.primary}
                strokeWidth={2.5}
                type="monotone"
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </ChartCard>

      <div className="grid gap-3 lg:grid-cols-[minmax(0,0.8fr)_minmax(0,1.2fr)]">
        <GlassCard className="p-5 sm:p-6">
          <p className="text-xs font-medium text-muted-foreground">Brier score</p>
          <p className="mt-2 text-3xl font-semibold tracking-tight text-foreground">{view.brier.toFixed(3)}</p>
          <p className="mt-1 text-xs text-muted-foreground">Lower scores indicate more accurate probability forecasts.</p>
        </GlassCard>

        <GlassCard className="border-primary/20 p-5 sm:p-6">
          <p className="text-xs font-medium text-muted-foreground">Largest calibration gap</p>
          <p className="mt-2 text-lg font-semibold text-foreground">
            Largest gap: {view.largestGap.points.toFixed(1)} points at {formatProbability(view.largestGap.predicted)} predicted
          </p>
          <p className="mt-1 text-xs text-muted-foreground">
            Observed late rate at this point: {formatProbability(view.largestGap.observed)}.
          </p>
        </GlassCard>
      </div>

      <InfoNote>
        If the curve is close to the diagonal, a 70% prediction means about 70% of such shipments were actually late.
      </InfoNote>
    </div>
  );
}
