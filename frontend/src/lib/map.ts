import { decode } from "@googlemaps/polyline-codec";

export type MapCoordinate = {
  lat: number;
  lng: number;
};

export type RouteBounds = {
  south: number;
  west: number;
  north: number;
  east: number;
};

export type ProjectedPoint = MapCoordinate & {
  x: number;
  y: number;
};

const STATUS_COLOURS = {
  stable: "#4ade80",
  caution: "#facc15",
  critical: "#f87171",
} as const;

const WEATHER_COLOURS = [
  { at: 0, channels: [34, 197, 94] },
  { at: 0.5, channels: [245, 158, 11] },
  { at: 1, channels: [239, 68, 68] },
] as const;

export function decodeRoutePolyline(encoded?: string | null): MapCoordinate[] {
  if (!encoded?.trim()) return [];

  try {
    const points = decode(encoded, 5)
      .map(([lat, lng]) => ({ lat, lng }))
      .filter((point) => Number.isFinite(point.lat) && Number.isFinite(point.lng));
    return points.length > 1 ? points : [];
  } catch {
    return [];
  }
}

export function getRouteBounds(points: readonly MapCoordinate[]): RouteBounds | null {
  if (points.length === 0) return null;

  const bounds = points.reduce(
    (result, point) => ({
      south: Math.min(result.south, point.lat),
      west: Math.min(result.west, point.lng),
      north: Math.max(result.north, point.lat),
      east: Math.max(result.east, point.lng),
    }),
    {
      south: Number.POSITIVE_INFINITY,
      west: Number.POSITIVE_INFINITY,
      north: Number.NEGATIVE_INFINITY,
      east: Number.NEGATIVE_INFINITY,
    },
  );

  if (bounds.south === bounds.north) {
    bounds.south -= 0.005;
    bounds.north += 0.005;
  }
  if (bounds.west === bounds.east) {
    bounds.west -= 0.005;
    bounds.east += 0.005;
  }

  return bounds;
}

export function projectCoordinates(
  points: readonly MapCoordinate[],
  width: number,
  height: number,
  padding = 28,
): ProjectedPoint[] {
  if (points.length === 0 || width - padding * 2 <= 0 || height - padding * 2 <= 0) return [];

  const meanLatitude = points.reduce((sum, point) => sum + point.lat, 0) / points.length;
  const longitudeScale = Math.cos((meanLatitude * Math.PI) / 180);
  const projected = points.map((point) => ({
    lat: point.lat,
    lng: point.lng,
    projectedX: point.lng * longitudeScale,
    projectedY: point.lat,
  }));
  const minX = Math.min(...projected.map((point) => point.projectedX));
  const maxX = Math.max(...projected.map((point) => point.projectedX));
  const minY = Math.min(...projected.map((point) => point.projectedY));
  const maxY = Math.max(...projected.map((point) => point.projectedY));
  const spanX = maxX - minX;
  const spanY = maxY - minY;
  const availableWidth = Math.max(0, width - padding * 2);
  const availableHeight = Math.max(0, height - padding * 2);
  const scaleX = spanX === 0 ? Number.POSITIVE_INFINITY : availableWidth / spanX;
  const scaleY = spanY === 0 ? Number.POSITIVE_INFINITY : availableHeight / spanY;
  const scale = spanX === 0 && spanY === 0 ? 1 : Math.min(scaleX, scaleY);
  const drawnWidth = spanX * scale;
  const drawnHeight = spanY * scale;
  const offsetX = (width - drawnWidth) / 2;
  const offsetY = (height - drawnHeight) / 2;

  return projected.map((point) => ({
    lat: point.lat,
    lng: point.lng,
    x: offsetX + (point.projectedX - minX) * scale,
    y: height - offsetY - (point.projectedY - minY) * scale,
  }));
}

export function projectEquirectangular(
  points: readonly MapCoordinate[],
  width: number,
  height: number,
  padding = 28,
): { x: number; y: number }[] {
  return projectCoordinates(points, width, height, padding).map(({ x, y }) => ({ x, y }));
}

export function getRouteStatusColour(status: keyof typeof STATUS_COLOURS): string {
  return STATUS_COLOURS[status];
}

export function getWeatherSeverityColour(severity: number): string {
  const position = Math.min(1, Math.max(0, severity));
  const stopIndex = position <= 0.5 ? 0 : 1;
  const from = WEATHER_COLOURS[stopIndex];
  const to = WEATHER_COLOURS[stopIndex + 1];
  const segment = (position - from.at) / (to.at - from.at);
  const channels = from.channels.map((channel, index) => channel + (to.channels[index] - channel) * segment);
  return `#${channels.map((channel) => Math.round(channel).toString(16).padStart(2, "0")).join("")}`;
}
