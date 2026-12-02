"use client";

import { InfoWindow, Map as GoogleMap, Marker, Polyline } from "@vis.gl/react-google-maps";
import { useState } from "react";

import { GlassCard } from "@/components/glass-card";
import type { AssessmentRecord } from "@/components/assessment-provider";
import { Badge } from "@/components/ui/badge";
import {
  decodeRoutePolyline,
  getRouteBounds,
  getRouteStatusColour,
  getWeatherSeverityColour,
  projectCoordinates,
} from "@/lib/map";
import { formatPercent } from "@/lib/format";

function weatherColour(severity: number) {
  return getWeatherSeverityColour(severity);
}

function formatWeatherTime(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return new Intl.DateTimeFormat("en-IN", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

function WeatherMarker({ point }: { point: AssessmentRecord["response"]["weather_points"][number] }) {
  const [marker, setMarker] = useState<google.maps.Marker | null>(null);
  const [isOpen, setIsOpen] = useState(false);
  const colour = weatherColour(point.severity);

  return (
    <>
      <Marker
        icon={{
          path: "M 0,-1 A 1,1 0 1,0 0,1 A 1,1 0 1,0 0,-1 Z",
          fillColor: colour,
          fillOpacity: 1,
          scale: 7,
          strokeColor: "#101827",
          strokeWeight: 2,
        }}
        position={{ lat: point.lat, lng: point.lng }}
        ref={setMarker}
        title={`Weather: ${point.summary}`}
        onClick={() => setIsOpen(true)}
      />
      {isOpen && marker ? (
        <InfoWindow anchor={marker} onClose={() => setIsOpen(false)}>
          <div className="max-w-52 space-y-1 text-slate-900">
            <p className="text-xs font-semibold">{formatWeatherTime(point.time)}</p>
            <p className="text-sm">{point.summary}</p>
          </div>
        </InfoWindow>
      ) : null}
    </>
  );
}

function RouteLegend({ status }: { status: AssessmentRecord["response"]["status"] }) {
  return (
    <div aria-label="Map legend" className="flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-muted-foreground">
      <span className="inline-flex items-center gap-2">
        <span aria-hidden="true" className="h-1 w-6 rounded-full" style={{ backgroundColor: getRouteStatusColour(status) }} />
        Route · {status}
      </span>
      <span className="inline-flex items-center gap-2">
        <span aria-hidden="true" className="flex items-center gap-0.5">
          {[0, 0.5, 1].map((severity) => (
            <span className="size-2 rounded-full" key={severity} style={{ backgroundColor: weatherColour(severity) }} />
          ))}
        </span>
        Weather severity · low to high
      </span>
    </div>
  );
}

function RouteSvgPreview({ assessment }: { assessment: AssessmentRecord }) {
  const { request, response } = assessment;
  const route = decodeRoutePolyline(response.route.polyline);
  const coordinates = [
    ...route,
    request.origin,
    request.destination,
    ...response.weather_points,
  ];
  const projected = projectCoordinates(coordinates, 640, 300, 30);
  const projectedRoute = projected.slice(0, route.length);
  const origin = projected[route.length];
  const destination = projected[route.length + 1];
  const weather = projected.slice(route.length + 2);
  const path = projectedRoute.map(({ x, y }) => `${x},${y}`).join(" ");
  const routeColour = getRouteStatusColour(response.status);

  return (
    <div className="relative h-[280px] overflow-hidden rounded-xl border border-white/10 bg-slate-950/55">
      <svg aria-label="Route preview map" className="absolute inset-0 h-full w-full" role="img" viewBox="0 0 640 300" preserveAspectRatio="xMidYMid meet">
        <defs>
          <pattern height="44" id="route-map-grid" patternUnits="userSpaceOnUse" width="44">
            <path d="M 44 0 L 0 0 0 44" fill="none" stroke="rgba(148,163,184,0.09)" strokeWidth="1" />
          </pattern>
          <linearGradient id="route-map-glow" x1="0" x2="1" y1="0" y2="1">
            <stop offset="0%" stopColor="#17243a" />
            <stop offset="100%" stopColor="#0b1220" />
          </linearGradient>
        </defs>
        <rect fill="url(#route-map-glow)" height="300" width="640" />
        <rect fill="url(#route-map-grid)" height="300" width="640" />
        {route.length > 0 ? (
          <>
            <polyline fill="none" points={path} stroke="rgba(2,6,23,0.8)" strokeLinecap="round" strokeLinejoin="round" strokeWidth="10" />
            <polyline fill="none" points={path} stroke={routeColour} strokeLinecap="round" strokeLinejoin="round" strokeWidth="5" />
          </>
        ) : null}
        <g>
          <circle cx={origin.x} cy={origin.y} fill="#0b1220" r="10" stroke="#e2e8f0" strokeWidth="2" />
          <text fill="#f8fafc" fontSize="11" fontWeight="700" textAnchor="middle" x={origin.x} y={origin.y + 4}>O</text>
          <text fill="#f8fafc" fontSize="11" fontWeight="600" textAnchor="middle" x={origin.x} y={origin.y - 15}>Origin</text>
          <circle cx={destination.x} cy={destination.y} fill="#0b1220" r="10" stroke="#e2e8f0" strokeWidth="2" />
          <text fill="#f8fafc" fontSize="11" fontWeight="700" textAnchor="middle" x={destination.x} y={destination.y + 4}>D</text>
          <text fill="#f8fafc" fontSize="11" fontWeight="600" textAnchor="middle" x={destination.x} y={destination.y - 15}>Destination</text>
        </g>
        {weather.map((point, index) => (
          <circle
            cx={point.x}
            cy={point.y}
            fill={weatherColour(response.weather_points[index].severity)}
            key={`${point.lat}-${point.lng}-${index}`}
            r="6"
            stroke="#0b1220"
            strokeWidth="2.5"
          />
        ))}
      </svg>
      <div className="absolute left-3 top-3 rounded-lg border border-white/10 bg-slate-950/75 px-2.5 py-1.5 text-[11px] font-medium text-slate-200 backdrop-blur">
        Map preview (Maps key not set)
      </div>
      {route.length === 0 ? (
        <div className="absolute inset-0 grid place-items-center bg-slate-950/35 px-4 pt-10 text-center text-sm font-medium text-white">
          Route not available
        </div>
      ) : null}
    </div>
  );
}

function GoogleRouteMap({ assessment }: { assessment: AssessmentRecord }) {
  const { request, response } = assessment;
  const route = decodeRoutePolyline(response.route.polyline);
  const routeBounds = getRouteBounds(route);
  const markerBounds = getRouteBounds([request.origin, request.destination, ...response.weather_points]);
  const bounds = routeBounds ?? markerBounds;
  const center = {
    lat: (request.origin.lat + request.destination.lat) / 2,
    lng: (request.origin.lng + request.destination.lng) / 2,
  };

  return (
    <div className="relative h-[280px] overflow-hidden rounded-xl border border-white/10 bg-slate-950/55">
      <GoogleMap
        className="h-full w-full"
        colorScheme="DARK"
        defaultBounds={bounds ? { ...bounds, padding: 48 } : undefined}
        defaultCenter={center}
        defaultZoom={5}
        gestureHandling="cooperative"
        mapTypeControl={false}
        streetViewControl={false}
        fullscreenControl={false}
      >
        {route.length > 0 ? (
          <Polyline
            path={route}
            strokeColor={getRouteStatusColour(response.status)}
            strokeOpacity={0.95}
            strokeWeight={5}
          />
        ) : null}
        <Marker label="A" position={request.origin} title={`Origin: ${request.origin.name}`} />
        <Marker label="B" position={request.destination} title={`Destination: ${request.destination.name}`} />
        {response.weather_points.map((point, index) => (
          <WeatherMarker key={`${point.time}-${point.lat}-${point.lng}-${index}`} point={point} />
        ))}
      </GoogleMap>
      {route.length === 0 ? (
        <div className="pointer-events-none absolute inset-0 grid place-items-center bg-slate-950/45 text-sm font-medium text-white">
          Route not available
        </div>
      ) : null}
    </div>
  );
}

export function RouteMap({
  assessment,
  title = "Route map",
}: {
  assessment: AssessmentRecord | null;
  title?: string;
}) {
  const hasMapsKey = Boolean(process.env.NEXT_PUBLIC_GOOGLE_MAPS_BROWSER_KEY?.trim());

  return (
    <GlassCard className="flex min-h-64 flex-col gap-4 overflow-hidden p-5 sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-base font-semibold text-white sm:text-lg">{title}</h2>
        {assessment ? (
          <Badge className="border-white/12 bg-white/5 text-slate-200" variant="outline">
            Traffic ratio · {formatPercent(assessment.response.route.traffic_ratio * 100)}
          </Badge>
        ) : null}
      </div>

      {assessment ? (
        <>
          {hasMapsKey ? <GoogleRouteMap assessment={assessment} /> : <RouteSvgPreview assessment={assessment} />}
          <RouteLegend status={assessment.response.status} />
        </>
      ) : (
        <>
          {!hasMapsKey ? <p className="text-xs font-medium text-primary">Map preview (Maps key not set)</p> : null}
          <div className="grid min-h-52 place-items-center rounded-xl border border-dashed border-white/12 bg-slate-950/20 px-5 text-center text-sm text-muted-foreground" role="status">
            <span>
              <span className="block font-medium text-foreground">Route not available</span>
              <span className="mt-1 block">Complete a shipment assessment to see its route here.</span>
            </span>
          </div>
        </>
      )}
    </GlassCard>
  );
}
