import { delay, http, HttpResponse } from "msw";

import analyticsCalibration from "@/mocks/contracts/analytics.calibration.json";
import analyticsImpact from "@/mocks/contracts/analytics.impact.json";
import analyticsLanes from "@/mocks/contracts/analytics.lanes.json";
import analyticsShap from "@/mocks/contracts/analytics.shap.json";
import analyticsThreshold from "@/mocks/contracts/analytics.threshold.json";
import assessResponse from "@/mocks/contracts/assess.response.json";
import historyResponse from "@/mocks/contracts/history.response.json";
import recommendResponse from "@/mocks/contracts/recommend.response.json";
import trackResponse from "@/mocks/contracts/track.response.json";
import whatIfResponse from "@/mocks/contracts/whatif.response.json";

const apiBaseUrl = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/+$/, "");

export const handlers = [
  http.post(`${apiBaseUrl}/assess`, async () => {
    await delay(400 + Math.random() * 401);
    return HttpResponse.json(assessResponse);
  }),
  http.post(`${apiBaseUrl}/whatif`, () => HttpResponse.json(whatIfResponse)),
  http.post(`${apiBaseUrl}/recommend`, () => HttpResponse.json(recommendResponse)),
  http.get(`${apiBaseUrl}/history`, () => HttpResponse.json(historyResponse)),
  http.get(`${apiBaseUrl}/track/:id`, () => HttpResponse.json(trackResponse)),
  http.get(`${apiBaseUrl}/analytics/threshold`, () => HttpResponse.json(analyticsThreshold)),
  http.get(`${apiBaseUrl}/analytics/impact`, () => HttpResponse.json(analyticsImpact)),
  http.get(`${apiBaseUrl}/analytics/lanes`, () => HttpResponse.json(analyticsLanes)),
  http.get(`${apiBaseUrl}/analytics/shap`, () => HttpResponse.json(analyticsShap)),
  http.get(`${apiBaseUrl}/analytics/calibration`, () => HttpResponse.json(analyticsCalibration)),
];
