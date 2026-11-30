import type { AssessResponse } from "@/lib/api/client";
import { formatPercent } from "@/lib/format";

type SegmentName = keyof AssessResponse["breakdown"];

const segments: { name: SegmentName; label: string; signal?: keyof AssessResponse["signals_available"]; color: string }[] = [
  { name: "base", label: "Base risk", color: "bg-primary" },
  { name: "weather", label: "Weather", signal: "weather", color: "bg-sky-400" },
  { name: "traffic", label: "Traffic", signal: "route_traffic", color: "bg-amber-400" },
  { name: "news", label: "News", signal: "news", color: "bg-violet-400" },
];

export function BreakdownBar({ response }: { response: AssessResponse }) {
  const total = segments.reduce((sum, segment) => sum + Math.max(0, response.breakdown[segment.name]), 0);

  return (
    <div className="space-y-5">
      <div
        className="flex h-4 w-full overflow-hidden rounded-full bg-white/8"
        role="img"
        aria-label={segments.map(({ name, label, signal }) => {
          const unavailable = signal ? !response.signals_available[signal] : false;
          return `${label}: ${formatPercent(response.breakdown[name])}${unavailable ? ", unavailable, not included" : ""}`;
        }).join("; ")}
      >
        {segments.map(({ name, signal, color }) => {
          const amount = Math.max(0, response.breakdown[name]);
          const unavailable = signal ? !response.signals_available[signal] : false;
          const width = total > 0 ? `${(amount / total) * 100}%` : "0%";
          return (
            <div
              key={name}
              title={unavailable ? "Unavailable, not included" : `${formatPercent(amount)} ${name}`}
              className={`${unavailable ? "bg-slate-500" : color} transition-[width]`}
              style={{ width }}
            />
          );
        })}
      </div>

      <ul className="grid gap-3 sm:grid-cols-2">
        {segments.map(({ name, label, signal, color }) => {
          const unavailable = signal ? !response.signals_available[signal] : false;
          return (
            <li
              key={name}
              title={unavailable ? "Unavailable, not included" : undefined}
              className={`flex items-center justify-between gap-3 rounded-xl border border-white/8 bg-white/[0.025] px-3 py-2.5 ${unavailable ? "text-slate-500" : "text-slate-200"}`}
            >
              <span className="flex items-center gap-2 text-sm">
                <span className={`size-2.5 shrink-0 rounded-full ${unavailable ? "bg-slate-500" : color}`} />
                {label}
                {unavailable && <span className="text-xs">Unavailable, not included</span>}
              </span>
              <span className="shrink-0 text-sm font-medium tabular-nums">
                {formatPercent(response.breakdown[name])}
              </span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
