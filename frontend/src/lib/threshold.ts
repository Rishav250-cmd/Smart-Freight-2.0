import type { AnalyticsResponse } from "@/lib/api/client";

export type ThresholdAnalytics = AnalyticsResponse<"threshold">;

export type ThresholdMetric = {
  threshold: number;
  precision: number;
  recall: number;
  f1: number;
  flagged: number;
};

export type ThresholdHistogramBin = {
  risk: number;
  late: number;
  onTime: number;
};

export type ThresholdView = {
  metrics: ThresholdMetric[];
  histogram: ThresholdHistogramBin[];
  totalShipments: number;
  min: number;
  max: number;
  sliderMin: number;
  sliderMax: number;
  sliderStep: number;
  sliderDisabled: boolean;
  best: ThresholdMetric;
  bestPosition: number;
  selected: ThresholdMetric;
  selectedIndex: number;
  flaggedPercent: number;
};

export function sortThresholdMetrics(data: ThresholdAnalytics): ThresholdMetric[] {
  return data.thresholds
    .map((threshold, index) => ({
      threshold,
      precision: data.precision[index],
      recall: data.recall[index],
      f1: data.f1[index],
      flagged: data.flagged[index],
    }))
    .sort((left, right) => left.threshold - right.threshold);
}

export function getNearestThresholdIndex(thresholds: readonly number[], value: number): number {
  if (thresholds.length === 0) return -1;

  let nearestIndex = 0;
  let nearestDistance = Math.abs(thresholds[0] - value);
  for (let index = 1; index < thresholds.length; index += 1) {
    const distance = Math.abs(thresholds[index] - value);
    const tolerance = Number.EPSILON * Math.max(1, Math.abs(value), Math.abs(thresholds[index])) * 4;
    if (distance < nearestDistance - tolerance) {
      nearestIndex = index;
      nearestDistance = distance;
    }
  }
  return nearestIndex;
}

export function getBestF1Threshold(data: ThresholdAnalytics): ThresholdMetric | null {
  const metrics = sortThresholdMetrics(data);
  if (metrics.length === 0) return null;

  return metrics.reduce((best, current) => (current.f1 > best.f1 ? current : best));
}

export function getThresholdView(data: ThresholdAnalytics, requestedThreshold: number): ThresholdView | null {
  const metrics = sortThresholdMetrics(data);
  if (metrics.length === 0 || data.score_histogram.bins.length === 0) return null;

  const selectedIndex = getNearestThresholdIndex(
    metrics.map((metric) => metric.threshold),
    requestedThreshold,
  );
  const totalShipments =
    data.score_histogram.late.reduce((sum, count) => sum + count, 0) +
    data.score_histogram.on_time.reduce((sum, count) => sum + count, 0);
  const min = metrics[0].threshold;
  const max = metrics[metrics.length - 1].threshold;
  const sliderDisabled = min === max;
  const padding = Math.max(Math.abs(min) * 0.05, 0.01);
  const sliderMin = sliderDisabled ? min - padding : min;
  const sliderMax = sliderDisabled ? max + padding : max;
  const range = sliderMax - sliderMin;
  const best = getBestF1Threshold(data);
  if (!best) return null;

  return {
    metrics,
    histogram: data.score_histogram.bins.map((risk, index) => ({
      risk,
      late: data.score_histogram.late[index],
      onTime: data.score_histogram.on_time[index],
    })),
    totalShipments,
    min,
    max,
    sliderMin,
    sliderMax,
    sliderStep: Math.max(range / 100, 0.001),
    sliderDisabled,
    best,
    bestPosition: ((best.threshold - sliderMin) / range) * 100,
    selected: metrics[selectedIndex],
    selectedIndex,
    flaggedPercent: totalShipments > 0 ? (metrics[selectedIndex].flagged / totalShipments) * 100 : 0,
  };
}
