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
  .strict();

const impactSchema = z
  .object({
    assumed_penalty_per_breach: z.number(),
    breaches_before: z.number().int(),
    breaches_after: z.number().int(),
    saved: z.number(),
    is_simulation: z.literal(true),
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
  .strict();

export const analyticsSchemas = {
  threshold: thresholdSchema,
  impact: impactSchema,
  lanes: lanesSchema,
  shap: shapSchema,
  calibration: calibrationSchema,
} as const;
