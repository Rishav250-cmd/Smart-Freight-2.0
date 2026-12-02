import { describe, expect, it } from "vitest";

import {
  getLaneCell,
  getLaneColour,
  getLaneMetricRange,
  getLaneRegions,
  getShippingModes,
  LOW_SAMPLE,
  type LaneRow,
} from "./lanes";

const rows: LaneRow[] = [
  { region: "South", shipping_mode: "Standard Class", late_rate: 0.29, avg_predicted_risk: 0.36, n: 216 },
  { region: "North", shipping_mode: "Second Class", late_rate: 0.11, avg_predicted_risk: 0.19, n: 24 },
  { region: "North", shipping_mode: "Standard Class", late_rate: 0.24, avg_predicted_risk: 0.31, n: 184 },
];

describe("lane helpers", () => {
  it("sorts regions by average predicted risk, highest first", () => {
    expect(getLaneRegions(rows)).toEqual([
      { name: "South", overallRisk: 0.36 },
      { name: "North", overallRisk: 0.25 },
    ]);
  });

  it("returns unique shipping modes in stable alphabetical order", () => {
    expect(getShippingModes(rows)).toEqual(["Second Class", "Standard Class"]);
  });

  it("returns values for present combinations and null for missing combinations", () => {
    expect(getLaneCell(rows, "North", "Second Class", "late_rate")).toMatchObject({
      value: 0.11,
      shipments: 24,
    });
    expect(getLaneCell(rows, "South", "Second Class", "late_rate")).toBeNull();
  });

  it("returns metric bounds for the legend", () => {
    expect(getLaneMetricRange(rows, "avg_predicted_risk")).toEqual({ min: 0.19, max: 0.36 });
    expect(getLaneMetricRange([], "late_rate")).toEqual({ min: null, max: null });
  });

  it("maps the metric range from green through amber to red", () => {
    expect(getLaneColour(0.1, 0.1, 0.9)).toBe("#166534");
    expect(getLaneColour(0.5, 0.1, 0.9)).toBe("#a16207");
    expect(getLaneColour(0.9, 0.1, 0.9)).toBe("#991b1b");
    expect(getLaneColour(0.5, 0.5, 0.5)).toBe("#a16207");
  });

  it("keeps the low sample threshold centralized", () => {
    expect(LOW_SAMPLE).toBe(30);
  });
});
