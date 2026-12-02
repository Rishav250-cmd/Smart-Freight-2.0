import { describe, expect, it } from "vitest";

import {
  getBestF1Threshold,
  getNearestThresholdIndex,
  getThresholdView,
  sortThresholdMetrics,
  type ThresholdAnalytics,
} from "./threshold";

function makeThresholdData(overrides: Partial<ThresholdAnalytics> = {}): ThresholdAnalytics {
  return {
    thresholds: [0.3, 0.5, 0.7],
    precision: [0.7, 0.8, 0.9],
    recall: [0.9, 0.8, 0.6],
    f1: [0.79, 0.8, 0.72],
    flagged: [90, 70, 40],
    score_histogram: {
      bins: [0.2, 0.5, 0.8],
      late: [10, 20, 15],
      on_time: [30, 20, 5],
    },
    ...overrides,
  };
}

describe("getNearestThresholdIndex", () => {
  it("picks the closest threshold index", () => {
    expect(getNearestThresholdIndex([0.3, 0.5, 0.7], 0.62)).toBe(2);
    expect(getNearestThresholdIndex([0.3, 0.5], 0.4)).toBe(0);
  });

  it("returns -1 for an empty threshold list", () => {
    expect(getNearestThresholdIndex([], 0.5)).toBe(-1);
  });
});

describe("threshold analytics helpers", () => {
  it("selects the threshold with the highest F1 score", () => {
    expect(getBestF1Threshold(makeThresholdData())).toMatchObject({ threshold: 0.5, f1: 0.8 });
  });

  it("sorts metric arrays by threshold without breaking their pairings", () => {
    const data = makeThresholdData({
      thresholds: [0.7, 0.3, 0.5],
      precision: [0.91, 0.73, 0.82],
      recall: [0.61, 0.92, 0.81],
      f1: [0.72, 0.81, 0.8],
      flagged: [41, 92, 71],
    });

    expect(sortThresholdMetrics(data)).toEqual([
      { threshold: 0.3, precision: 0.73, recall: 0.92, f1: 0.81, flagged: 92 },
      { threshold: 0.5, precision: 0.82, recall: 0.81, f1: 0.8, flagged: 71 },
      { threshold: 0.7, precision: 0.91, recall: 0.61, f1: 0.72, flagged: 41 },
    ]);
    expect(getThresholdView(data, 0.62)?.selected.threshold).toBe(0.7);
  });

  it("handles a single-point threshold array", () => {
    const data = makeThresholdData({
      thresholds: [0.45],
      precision: [0.8],
      recall: [0.75],
      f1: [0.77],
      flagged: [25],
    });

    expect(getNearestThresholdIndex([0.45], 0.9)).toBe(0);
    expect(getBestF1Threshold(data)).toMatchObject({ threshold: 0.45, f1: 0.77 });
    expect(getThresholdView(data, 0.9)).toMatchObject({
      min: 0.45,
      max: 0.45,
      selectedIndex: 0,
      sliderDisabled: true,
    });
  });

  it("computes the flagged share using both histogram class totals", () => {
    expect(getThresholdView(makeThresholdData(), 0.5)).toMatchObject({
      totalShipments: 100,
      flaggedPercent: 70,
    });
  });
});
