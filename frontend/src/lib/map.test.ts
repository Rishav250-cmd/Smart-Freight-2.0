import { describe, expect, it } from "vitest";

import {
  decodeRoutePolyline,
  getRouteBounds,
  getRouteStatusColour,
  getWeatherSeverityColour,
  projectCoordinates,
} from "./map";

describe("decodeRoutePolyline", () => {
  it("decodes encoded points into latitude and longitude objects", () => {
    expect(decodeRoutePolyline("_p~iF~ps|U_ulLnnqC_mqNvxq`@")).toEqual([
      { lat: 38.5, lng: -120.2 },
      { lat: 40.7, lng: -120.95 },
      { lat: 43.252, lng: -126.453 },
    ]);
  });

  it("returns an empty path for missing, blank, or malformed values", () => {
    expect(decodeRoutePolyline(undefined)).toEqual([]);
    expect(decodeRoutePolyline("   ")).toEqual([]);
    expect(decodeRoutePolyline("abc")).toEqual([]);
  });
});

describe("getRouteBounds", () => {
  it("returns the outer latitude and longitude bounds", () => {
    expect(getRouteBounds([{ lat: 5, lng: 12 }, { lat: -2, lng: 8 }, { lat: 4, lng: 20 }])).toEqual({
      north: 5,
      south: -2,
      east: 20,
      west: 8,
    });
  });

  it("returns null for an empty route", () => {
    expect(getRouteBounds([])).toBeNull();
  });
});

describe("projectEquirectangular", () => {
  it("fits projected points within the padded view box", () => {
    const points = projectCoordinates(
      [{ lat: 37, lng: -123 }, { lat: 38, lng: -121 }, { lat: 40, lng: -120 }],
      300,
      180,
      20,
    );

    expect(points).toHaveLength(3);
    for (const point of points) {
      expect(point.x).toBeGreaterThanOrEqual(20);
      expect(point.x).toBeLessThanOrEqual(280);
      expect(point.y).toBeGreaterThanOrEqual(20);
      expect(point.y).toBeLessThanOrEqual(160);
    }
  });

  it("uses longitude scaled by cosine of mean latitude", () => {
    const points = projectCoordinates(
      [{ lat: 60, lng: 0 }, { lat: 60, lng: 10 }],
      200,
      100,
      0,
    );

    expect(points[0].x).toBeCloseTo(0);
    expect(points[1].x).toBeCloseTo(200);
    expect(points[0].y).toBeCloseTo(50);
    expect(points[1].y).toBeCloseTo(50);
  });

  it("handles a single point and invalid view boxes", () => {
    expect(projectCoordinates([{ lat: 1, lng: 2 }], 100, 100)).toEqual([
      { lat: 1, lng: 2, x: 50, y: 50 },
    ]);
    expect(projectCoordinates([{ lat: 1, lng: 2 }], 40, 40, 20)).toEqual([]);
  });
});

describe("map colours", () => {
  it("maps assessment status to the route colour", () => {
    expect(getRouteStatusColour("stable")).toBe("#4ade80");
    expect(getRouteStatusColour("caution")).toBe("#facc15");
    expect(getRouteStatusColour("critical")).toBe("#f87171");
  });

  it("maps weather severity from green through amber to red", () => {
    expect(getWeatherSeverityColour(0)).toBe("#22c55e");
    expect(getWeatherSeverityColour(0.5)).toBe("#f59e0b");
    expect(getWeatherSeverityColour(1)).toBe("#ef4444");
    expect(getWeatherSeverityColour(2)).toBe("#ef4444");
  });
});
