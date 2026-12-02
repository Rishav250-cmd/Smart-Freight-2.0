import { describe, expect, it } from "vitest";

import { getCalibrationView, type CalibrationAnalytics } from "./calibration";

function makeCalibrationData(overrides: Partial<CalibrationAnalytics> = {}): CalibrationAnalytics {
  return {
    bin_mean_predicted: [0.2, 0.5, 0.8],
    bin_fraction_positive: [0.25, 0.45, 0.9],
    brier: 0.14,
    ...overrides,
  };
}

describe("getCalibrationView", () => {
  it("sorts predicted probability pairs and finds the largest absolute gap", () => {
    const view = getCalibrationView(
      makeCalibrationData({
        bin_mean_predicted: [0.8, 0.2, 0.5],
        bin_fraction_positive: [0.95, 0.25, 0.4],
      }),
    );

    expect(view?.points).toEqual([
      { meanPredicted: 0.2, fractionPositive: 0.25 },
      { meanPredicted: 0.5, fractionPositive: 0.4 },
      { meanPredicted: 0.8, fractionPositive: 0.95 },
    ]);
    expect(view?.largestGap.points).toBeCloseTo(15);
    expect(view?.largestGap.predicted).toBe(0.8);
    expect(view?.largestGap.observed).toBe(0.95);
  });

  it("returns a zero-point gap when observations match predictions", () => {
    const view = getCalibrationView(
      makeCalibrationData({
        bin_mean_predicted: [0.25, 0.75],
        bin_fraction_positive: [0.25, 0.75],
      }),
    );

    expect(view?.largestGap.points).toBe(0);
  });

  it("returns null for empty calibration arrays", () => {
    expect(
      getCalibrationView(
        makeCalibrationData({ bin_mean_predicted: [], bin_fraction_positive: [] }),
      ),
    ).toBeNull();
  });
});
