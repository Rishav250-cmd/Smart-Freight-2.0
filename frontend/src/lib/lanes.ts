import type { AnalyticsResponse } from "@/lib/api/client";

export const LOW_SAMPLE = 30;

export type LaneMetric = "late_rate" | "avg_predicted_risk";
export type LaneRow = AnalyticsResponse<"lanes">[number];

export type LaneCell = {
  region: string;
  shippingMode: string;
  value: number;
  shipments: number;
} | null;

export type LaneRegion = {
  name: string;
  overallRisk: number;
};

export function getLaneRegions(rows: readonly LaneRow[]): LaneRegion[] {
  const byRegion = new Map<string, { total: number; count: number }>();

  for (const row of rows) {
    const summary = byRegion.get(row.region) ?? { total: 0, count: 0 };
    summary.total += row.avg_predicted_risk;
    summary.count += 1;
    byRegion.set(row.region, summary);
  }

  return [...byRegion.entries()]
    .map(([name, summary]) => ({ name, overallRisk: summary.total / summary.count }))
    .sort((left, right) => right.overallRisk - left.overallRisk || left.name.localeCompare(right.name));
}

export function getShippingModes(rows: readonly LaneRow[]): string[] {
  return [...new Set(rows.map((row) => row.shipping_mode))].sort((left, right) => left.localeCompare(right));
}

export function getLaneCell(
  rows: readonly LaneRow[],
  region: string,
  shippingMode: string,
  metric: LaneMetric,
): LaneCell {
  const row = rows.find((item) => item.region === region && item.shipping_mode === shippingMode);
  return row ? { region, shippingMode, value: row[metric], shipments: row.n } : null;
}

export function getLaneMetricRange(rows: readonly LaneRow[], metric: LaneMetric) {
  const values = rows.map((row) => row[metric]);
  return values.length
    ? { min: Math.min(...values), max: Math.max(...values) }
    : { min: null, max: null };
}

const colourStops = [
  { at: 0, rgb: [22, 101, 52] },
  { at: 0.5, rgb: [161, 98, 7] },
  { at: 1, rgb: [153, 27, 27] },
] as const;

function toHex(value: number) {
  return Math.round(value).toString(16).padStart(2, "0");
}

export function getLaneColour(value: number, min: number, max: number): string {
  const position = max === min ? 0.5 : Math.min(1, Math.max(0, (value - min) / (max - min)));
  const stopIndex = position <= 0.5 ? 0 : 1;
  const from = colourStops[stopIndex];
  const to = colourStops[stopIndex + 1];
  const localPosition = (position - from.at) / (to.at - from.at);
  const channels = from.rgb.map((channel, index) =>
    channel + (to.rgb[index] - channel) * localPosition,
  );

  return `#${channels.map(toHex).join("")}`;
}

export function formatLanePercent(value: number): string {
  return `${(value * 100).toFixed(1)}%`;
}
