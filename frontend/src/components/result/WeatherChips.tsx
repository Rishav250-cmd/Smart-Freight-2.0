import type { AssessResponse } from "@/lib/api/client";
import { formatPercent } from "@/lib/format";
import { cn } from "@/lib/utils";

type WeatherPoint = AssessResponse["weather_points"][number];

function severityClass(severity: number) {
  if (severity >= 0.7) return "border-status-critical/30 bg-status-critical/10 text-status-critical";
  if (severity >= 0.35) return "border-status-caution/30 bg-status-caution/10 text-status-caution";
  return "border-status-stable/30 bg-status-stable/10 text-status-stable";
}

function formatTime(time: string) {
  const date = new Date(time);
  if (Number.isNaN(date.getTime())) return time;
  return new Intl.DateTimeFormat("en-IN", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

export function WeatherChips({ points }: { points: WeatherPoint[] }) {
  if (points.length === 0) {
    return <p className="text-sm text-muted-foreground">No weather points available for this route.</p>;
  }

  return (
    <ul className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
      {points.map((point, index) => (
        <li
          key={`${point.time}-${point.lat}-${point.lng}-${index}`}
          className={cn("rounded-xl border px-4 py-3", severityClass(point.severity))}
        >
          <div className="flex items-center justify-between gap-3">
            <time className="text-xs font-medium">{formatTime(point.time)}</time>
            <span className="text-xs tabular-nums">{formatPercent(point.severity * 100)}</span>
          </div>
          <p className="mt-2 text-sm leading-5">{point.summary}</p>
        </li>
      ))}
    </ul>
  );
}
