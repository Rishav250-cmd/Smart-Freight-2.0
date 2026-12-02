import type { AnalyticsResponse } from "@/lib/api/client";

export type CalibrationAnalytics = AnalyticsResponse<"calibration">;

export type CalibrationPoint = {
  meanPredicted: number;
  fractionPositive: number;
};

export type CalibrationView = {
  points: CalibrationPoint[];
  brier: number;
  largestGap: {
    points: number;
    predicted: number;
    observed: number;
  };
};

export function getCalibrationView(data: CalibrationAnalytics): CalibrationView | null {
  if (data.bin_mean_predicted.length === 0) return null;

  const points = data.bin_mean_predicted
    .map((meanPredicted, index) => ({
      meanPredicted,
      fractionPositive: data.bin_fraction_positive[index],
    }))
    .sort((left, right) => left.meanPredicted - right.meanPredicted);

  const largestGapPoint = points.reduce((largest, point) =>
    Math.abs(point.fractionPositive - point.meanPredicted) >
    Math.abs(largest.fractionPositive - largest.meanPredicted)
      ? point
      : largest,
  );

  return {
    points,
    brier: data.brier,
    largestGap: {
      points: Math.abs(largestGapPoint.fractionPositive - largestGapPoint.meanPredicted) * 100,
      predicted: largestGapPoint.meanPredicted,
      observed: largestGapPoint.fractionPositive,
    },
  };
}
