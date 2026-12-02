import type { ReactNode } from "react";

import { GlassCard } from "@/components/glass-card";
import { cn } from "@/lib/utils";

export type ChartCardState = "ready" | "loading" | "error" | "empty";

type ChartCardProps = {
  title: string;
  subtitle?: string;
  badge?: ReactNode;
  state?: ChartCardState;
  loadingSlot?: ReactNode;
  errorSlot?: ReactNode;
  emptySlot?: ReactNode;
  children?: ReactNode;
  className?: string;
};

export function ChartCard({
  title,
  subtitle,
  badge,
  state = "ready",
  loadingSlot,
  errorSlot,
  emptySlot,
  children,
  className,
}: ChartCardProps) {
  const stateContent = {
    loading: loadingSlot ?? <p>Loading chart…</p>,
    error: errorSlot ?? <p>We couldn’t load this chart. Try again later.</p>,
    empty: emptySlot ?? <p>No data is available for this chart yet.</p>,
  };

  return (
    <GlassCard
      aria-labelledby={`${title.replace(/\W+/g, "-").toLowerCase()}-chart-title`}
      aria-busy={state === "loading"}
      className={cn("p-5 sm:p-6", className)}
      role="region"
    >
      <div className="flex items-start justify-between gap-4">
        <div className="space-y-1">
          <h2
            className="text-base font-semibold text-foreground sm:text-lg"
            id={`${title.replace(/\W+/g, "-").toLowerCase()}-chart-title`}
          >
            {title}
          </h2>
          {subtitle ? <p className="text-sm leading-6 text-muted-foreground">{subtitle}</p> : null}
        </div>
        {badge ? <div className="shrink-0">{badge}</div> : null}
      </div>

      <div className="mt-6 min-h-36">
        {state === "ready" ? (
          children
        ) : (
          <div
            className="flex min-h-36 items-center justify-center rounded-xl border border-white/8 bg-slate-950/20 px-5 py-8 text-center text-sm text-muted-foreground"
            role={state === "error" ? "alert" : "status"}
          >
            {stateContent[state]}
          </div>
        )}
      </div>
    </GlassCard>
  );
}
