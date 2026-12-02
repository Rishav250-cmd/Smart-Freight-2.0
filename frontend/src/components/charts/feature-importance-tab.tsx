"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  LabelList,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { ChartCard } from "@/components/charts/chart-card";
import { DataSourceBadge } from "@/components/charts/data-source-badge";
import { InfoNote } from "@/components/charts/info-note";
import { useAnalytics } from "@/lib/api/hooks";
import { chartTheme } from "@/lib/chartTheme";
import { getFeatureLabel } from "@/lib/featureLabels";

const cardTitle = "Feature importance";
const cardSubtitle = "Average absolute SHAP value for each feature across the analytics sample.";

export function FeatureImportanceTab() {
  const analytics = useAnalytics("shap");

  if (analytics.isPending) {
    return <ChartCard state="loading" subtitle={cardSubtitle} title={cardTitle} />;
  }

  if (analytics.isError) {
    return (
      <ChartCard
        errorSlot={<p>{analytics.error.message || "Feature importance data could not be loaded."}</p>}
        state="error"
        subtitle={cardSubtitle}
        title={cardTitle}
      />
    );
  }

  const result = analytics.data;
  const features = [...result.data].sort((left, right) => right.mean_abs_shap - left.mean_abs_shap).slice(0, 15);
  if (features.length === 0) {
    return (
      <ChartCard
        emptySlot={<p>No feature importance values are available yet.</p>}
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
        <div
          className="w-full"
          role="img"
          aria-label="Horizontal bar chart of the top feature importances by mean absolute SHAP value"
          style={{ height: Math.max(420, features.length * 34) }}
        >
          <ResponsiveContainer height="100%" width="100%">
            <BarChart
              data={features}
              layout="vertical"
              margin={{ top: 8, right: 48, bottom: 8, left: 8 }}
            >
              <CartesianGrid stroke={chartTheme.colors.grid} strokeDasharray="3 6" vertical={false} />
              <XAxis
                axisLine={{ stroke: chartTheme.colors.grid }}
                domain={[0, "dataMax"]}
                tick={{ fill: chartTheme.colors.muted, fontSize: 11 }}
                tickLine={false}
                type="number"
              />
              <YAxis
                axisLine={false}
                dataKey="feature"
                tick={{ fill: chartTheme.colors.text, fontSize: 12 }}
                tickFormatter={getFeatureLabel}
                tickLine={false}
                type="category"
                width={176}
              />
              <Tooltip
                contentStyle={chartTheme.tooltip.contentStyle}
                cursor={chartTheme.tooltip.cursor}
                formatter={(value) => Number(value).toFixed(3)}
                itemStyle={chartTheme.tooltip.itemStyle}
                labelFormatter={(label) => getFeatureLabel(String(label))}
                labelStyle={chartTheme.tooltip.labelStyle}
              />
              <Bar
                dataKey="mean_abs_shap"
                fill={chartTheme.colors.primary}
                isAnimationActive={false}
                name="Mean absolute SHAP"
                radius={[0, 6, 6, 0]}
              >
                <LabelList
                  dataKey="mean_abs_shap"
                  fill={chartTheme.colors.text}
                  fontSize={11}
                  formatter={(value) => Number(value).toFixed(3)}
                  position="right"
                />
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </ChartCard>

      <InfoNote>Longer bar means the feature has more influence on the predicted risk, on average.</InfoNote>
    </div>
  );
}
