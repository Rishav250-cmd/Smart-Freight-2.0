import { describe, expect, it } from "vitest";

import { getFeatureLabel } from "./featureLabels";

describe("getFeatureLabel", () => {
  it("uses the friendly label map when a feature is known", () => {
    expect(getFeatureLabel("route_distance_km")).toBe("Route Distance (km)");
  });

  it("turns unknown snake_case names into Title Case", () => {
    expect(getFeatureLabel("weather_alert_count")).toBe("Weather Alert Count");
  });

  it("splits unknown camelCase names into Title Case", () => {
    expect(getFeatureLabel("averageTransitHours")).toBe("Average Transit Hours");
  });
});
