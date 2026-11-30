import { describe, expect, it } from "vitest";

import { formatDistanceKm, formatINR, formatMinutes, formatPercent } from "./format";

describe("formatINR", () => {
  it("formats rupees using Indian digit grouping", () => {
    expect(formatINR(123456.78)).toBe("₹1,23,456.78");
  });
});

describe("formatPercent", () => {
  it("formats percentage points", () => {
    expect(formatPercent(12.5)).toBe("12.5%");
  });
});

describe("formatMinutes", () => {
  it("formats hours and remaining minutes", () => {
    expect(formatMinutes(1520)).toBe("25 h 20 min");
  });

  it("formats minute-only and whole-hour values", () => {
    expect(formatMinutes(45)).toBe("45 min");
    expect(formatMinutes(60)).toBe("1 h");
  });
});

describe("formatDistanceKm", () => {
  it("formats a distance with the km unit", () => {
    expect(formatDistanceKm(12.5)).toBe("12.5 km");
  });
});
