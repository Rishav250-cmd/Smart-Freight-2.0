import type { AssessResponse } from "@/lib/api/client";
import { formatPercent } from "@/lib/format";

type DelayGaugeProps = {
  delayPct: AssessResponse["delay_pct"];
  status: AssessResponse["status"];
};

const statusColor = {
  stable: "var(--status-stable)",
  caution: "var(--status-caution)",
  critical: "var(--status-critical)",
} satisfies Record<AssessResponse["status"], string>;

export function DelayGauge({ delayPct, status }: DelayGaugeProps) {
  const value = Math.max(0, Math.min(100, delayPct));

  return (
    <div className="flex flex-col items-center gap-4" aria-label={`Delay risk ${formatPercent(value)}`}>
      <div
        role="meter"
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={value}
        aria-label="Delay risk"
        className="grid size-48 place-items-center rounded-full p-3 sm:size-56"
        style={{
          background: `conic-gradient(from -90deg, ${statusColor[status]} ${value}%, oklch(1 0 0 / 0.1) ${value}% 100%)`,
        }}
      >
        <div className="flex size-full flex-col items-center justify-center rounded-full border border-white/10 bg-slate-950/90 text-center shadow-inner">
          <span className="text-5xl font-semibold tracking-tight text-white sm:text-6xl">
            {formatPercent(value)}
          </span>
          <span className="mt-1 text-xs tracking-wide text-muted-foreground uppercase">Delay risk</span>
        </div>
      </div>
    </div>
  );
}
