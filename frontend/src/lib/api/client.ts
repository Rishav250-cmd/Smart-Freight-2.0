import type { components, paths } from "@/lib/api/schema";

export type AssessRequest = components["schemas"]["AssessRequest"];
export type AssessResponse = components["schemas"]["AssessResponse"];
export type WhatIfRequest = components["schemas"]["WhatIfRequest"];
export type WhatIfResponse = components["schemas"]["WhatIfResponse"];
export type RecommendResponse = components["schemas"]["RecommendResponse"];
export type HistoryResponse = components["schemas"]["HistoryResponse"];
export type TrackResponse = components["schemas"]["TrackResponse"];
type TrackId = NonNullable<paths["/track/{id}"]["get"]>["parameters"]["path"]["id"];

type AnalyticsRoute = Extract<keyof paths, `/analytics/${string}`>;
type RouteName<Route> = Route extends `/analytics/${infer Name}` ? Name : never;
type AnalyticsOperation<Name extends string> =
  paths[Extract<AnalyticsRoute, `/analytics/${Name}`>] extends { get: infer Operation }
    ? Operation
    : never;
type JsonResponse<Operation> = Operation extends {
  responses: {
    200: { content: { "application/json": infer Response } };
  };
}
  ? Response
  : never;

export type AnalyticsName = RouteName<AnalyticsRoute>;
export type AnalyticsResponse<Name extends AnalyticsName> = JsonResponse<AnalyticsOperation<Name>>;

const REQUEST_TIMEOUT_MS = 15_000;

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
    readonly detail?: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

function getApiBaseUrl() {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL?.replace(/\/+$/, "");
  if (!baseUrl) {
    throw new ApiError(0, "NEXT_PUBLIC_API_URL is not configured.");
  }
  return baseUrl;
}

function getErrorDetail(body: unknown): unknown {
  if (typeof body === "object" && body !== null && "detail" in body) {
    return body.detail;
  }
  return body;
}

function getErrorMessage(status: number, detail: unknown) {
  if (status === 422) {
    return "Request validation failed.";
  }
  if (typeof detail === "string" && detail.length > 0) {
    return detail;
  }
  return `API request failed with status ${status}.`;
}

async function requestJson<Response>(path: string, init: RequestInit = {}): Promise<Response> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  if (init.body !== undefined && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  try {
    const response = await fetch(`${getApiBaseUrl()}${path}`, {
      ...init,
      headers,
      signal: controller.signal,
    });
    const body: unknown = await response.json().catch(() => undefined);

    if (!response.ok) {
      const detail = getErrorDetail(body);
      throw new ApiError(response.status, getErrorMessage(response.status, detail), detail);
    }

    return body as Response;
  } catch (error) {
    if (error instanceof ApiError) {
      throw error;
    }
    if (controller.signal.aborted) {
      throw new ApiError(408, "API request timed out.");
    }
    throw new ApiError(0, error instanceof Error ? error.message : "Network request failed.");
  } finally {
    clearTimeout(timeout);
  }
}

function postJson<Response>(path: string, request: unknown): Promise<Response> {
  return requestJson<Response>(path, {
    method: "POST",
    body: JSON.stringify(request),
  });
}

export function assess(req: AssessRequest): Promise<AssessResponse> {
  return postJson<AssessResponse>("/assess", req);
}

export function whatif(req: WhatIfRequest): Promise<WhatIfResponse> {
  return postJson<WhatIfResponse>("/whatif", req);
}

export function recommend(): Promise<RecommendResponse> {
  return requestJson<RecommendResponse>("/recommend", { method: "POST" });
}

export function getHistory(): Promise<HistoryResponse> {
  return requestJson<HistoryResponse>("/history");
}

export function getTrack(id: TrackId): Promise<TrackResponse> {
  return requestJson<TrackResponse>(`/track/${encodeURIComponent(id)}`);
}

export function getAnalytics<Name extends AnalyticsName>(
  name: Name,
): Promise<AnalyticsResponse<Name>> {
  return requestJson<AnalyticsResponse<Name>>(`/analytics/${encodeURIComponent(name)}`);
}
