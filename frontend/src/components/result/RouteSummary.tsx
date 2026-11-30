import { Badge } from "@/components/ui/badge";
import type { AssessResponse } from "@/lib/api/client";
import { formatDistanceKm, formatMinutes, formatPercent } from "@/lib/format";

export function RouteSummary({ route }: { route: AssessResponse["route"] }) {
  const isLiveTraffic = route.source === "google";
  const metrics = [
    { label: "Distance", value: formatDistanceKm(route.distance_km) },
    { label: "Normal time", value: formatMinutes(route.normal_min) },
    { label: "Traffic time", value: formatMinutes(route.traffic_min) },
    { label: "Traffic ratio", value: formatPercent(route.traffic_ratio * 100) },
  ];

  return (
    <div className="space-y-5">
      <Badge
        variant="outline"
        className={isLiveTraffic
          ? "border-status-stable/30 bg-status-stable/10 text-status-stable"
          : "border-white/12 bg-white/5 text-muted-foreground"}
      >
        {isLiveTraffic ? "Live traffic" : "Traffic unavailable (fallback route)"}
      </Badge>
      <dl className="grid grid-cols-2 gap-3">
        {metrics.map(({ label, value }) => (
          <div key={label} className="rounded-xl border border-white/8 bg-white/[0.025] px-3 py-3">
            <dt className="text-xs text-muted-foreground">{label}</dt>
            <dd className="mt-1 text-base font-medium text-white tabular-nums">{value}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
