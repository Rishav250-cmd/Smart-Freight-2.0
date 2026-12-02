import { z } from "zod";

const thresholdSchema = z
  .object({
    thresholds: z.array(z.number()),
    precision: z.array(z.number()),
    recall: z.array(z.number()),
    f1: z.array(z.number()),
    flagged: z.array(z.number().int()),
    score_histogram: z
      .object({
        bins: z.array(z.number()),
        late: z.array(z.number().int()),
        on_time: z.array(z.number().int()),
      })
      .strict(),
  })
  .strict()
  .superRefine((data, context) => {
    const metricLength = data.thresholds.length;
    for (const key of ["precision", "recall", "f1", "flagged"] as const) {
      if (data[key].length !== metricLength) {
        context.addIssue({
          code: "custom",
          message: `${key} must have one value per threshold.`,
          path: [key],
        });
      }
    }

    const histogramLength = data.score_histogram.bins.length;
    for (const key of ["late", "on_time"] as const) {
      if (data.score_histogram[key].length !== histogramLength) {
        context.addIssue({
          code: "custom",
          message: `score_histogram.${key} must have one count per bin.`,
          path: ["score_histogram", key],
        });
      }
    }
  });

const impactSchema = z
  .object({
    assumed_penalty_per_breach: z.number(),
    breaches_before: z.number().int(),
    breaches_after: z.number().int(),
    saved: z.number(),
    is_simulation: z.boolean().optional(),
  })
  .strict();

const lanesSchema = z.array(
  z
    .object({
      region: z.string(),
      shipping_mode: z.string(),
      late_rate: z.number(),
      avg_predicted_risk: z.number(),
      n: z.number().int(),
    })
    .strict(),
);

const shapSchema = z.array(
  z
    .object({
      feature: z.string(),
      mean_abs_shap: z.number(),
    })
    .strict(),
);

const calibrationSchema = z
  .object({
    bin_mean_predicted: z.array(z.number()),
    bin_fraction_positive: z.array(z.number()),
    brier: z.number(),
  })
  .strict()
  .superRefine((data, context) => {
    if (data.bin_mean_predicted.length !== data.bin_fraction_positive.length) {
      context.addIssue({
        code: "custom",
        message: "Calibration arrays must have one observed rate per predicted probability.",
        path: ["bin_fraction_positive"],
      });
    }
  });

export const analyticsSchemas = {
  threshold: thresholdSchema,
  impact: impactSchema,
  lanes: lanesSchema,
  shap: shapSchema,
  calibration: calibrationSchema,
} as const;
