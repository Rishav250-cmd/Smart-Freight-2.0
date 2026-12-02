"use client";

import { useState } from "react";

import { ChartCard } from "@/components/charts/chart-card";
import { DataSourceBadge } from "@/components/charts/data-source-badge";
import { GlassCard } from "@/components/glass-card";
import { Button } from "@/components/ui/button";
import { useAnalytics } from "@/lib/api/hooks";
import {
  formatLanePercent,
  getLaneCell,
  getLaneColour,
  getLaneMetricRange,
  getLaneRegions,
  getShippingModes,
  LOW_SAMPLE,
  type LaneMetric,
} from "@/lib/lanes";

const metricOptions: { value: LaneMetric; label: string }[] = [
  { value: "late_rate", label: "Actual late rate" },
  { value: "avg_predicted_risk", label: "Predicted risk" },
];

export default function LanesPage() {
  const analytics = useAnalytics("lanes");
  const [metric, setMetric] = useState<LaneMetric>("late_rate");

  const rows = analytics.data?.data ?? [];
  const regions = getLaneRegions(rows);
  const shippingModes = getShippingModes(rows);
  const range = getLaneMetricRange(rows, metric);

  return (
    <section className="mx-auto flex w-full max-w-7xl flex-col gap-7 px-4 py-10 sm:px-6 sm:py-14 lg:px-8">
      <header className="max-w-3xl space-y-3">
        <p className="text-xs font-semibold tracking-[0.18em] text-primary uppercase">Operations</p>
        <h1 className="text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">Lane insights</h1>
        <p className="text-sm leading-6 text-muted-foreground sm:text-base">
          Compare actual late rates and predicted shipment risk across regions and shipping modes.
        </p>
      </header>

      <ChartCard
        badge={analytics.data ? <DataSourceBadge source={analytics.data.source} /> : undefined}
        className="p-4 sm:p-6"
        emptySlot={<p>The lanes response contains no region and shipping mode combinations yet.</p>}
        errorSlot={
          <div className="flex flex-col items-center gap-3">
            <p>{analytics.error?.message || "Lane analytics could not be loaded."}</p>
            <Button onClick={() => void analytics.refetch()} size="sm" variant="outline">Try again</Button>
          </div>
        }
        state={analytics.isPending ? "loading" : analytics.isError ? "error" : rows.length === 0 ? "empty" : "ready"}
        subtitle="Each cell shows the percentage for that region and shipping mode. Hover or focus a cell for its shipment count."
        title="Late rate and predicted risk"
      >
        <div className="space-y-5">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="text-sm font-medium text-foreground">Colour by</p>
              <p className="mt-1 text-xs text-muted-foreground">Rows are ordered by overall predicted risk.</p>
            </div>
            <div aria-label="Heatmap metric" className="flex w-fit rounded-xl border border-white/10 bg-white/[0.04] p-1" role="radiogroup">
              {metricOptions.map((option) => (
                <button
                  aria-checked={metric === option.value}
                  className={`min-h-9 rounded-lg px-3 text-sm font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary ${
                    metric === option.value ? "bg-white/10 text-foreground" : "text-muted-foreground hover:text-foreground"
                  }`}
                  key={option.value}
                  onClick={() => setMetric(option.value)}
                  role="radio"
                  type="button"
                >
                  {option.label}
                </button>
              ))}
            </div>
          </div>

          <div
            aria-label={`${metricOptions.find((option) => option.value === metric)?.label} by region and shipping mode`}
            className="overflow-x-auto rounded-xl border border-white/10"
            role="grid"
          >
            <div
              className="grid min-w-[42rem] gap-px bg-white/10"
              role="row"
              style={{ gridTemplateColumns: `minmax(9rem, 1.2fr) repeat(${shippingModes.length}, minmax(8rem, 1fr))` }}
            >
              <div className="bg-slate-950/60 p-3 text-xs font-semibold text-muted-foreground" role="columnheader">Region</div>
              {shippingModes.map((mode) => (
                <div className="bg-slate-950/60 p-3 text-xs font-semibold text-foreground" key={mode} role="columnheader">
                  {mode}
                </div>
              ))}
            </div>

            {regions.map((region) => (
              <div
                className="grid min-w-[42rem] gap-px bg-white/10"
                key={region.name}
                role="row"
                style={{ gridTemplateColumns: `minmax(9rem, 1.2fr) repeat(${shippingModes.length}, minmax(8rem, 1fr))` }}
              >
                <div className="flex flex-col justify-center gap-1 bg-slate-950/45 p-3" role="rowheader">
                  <span className="text-sm font-medium text-foreground">{region.name}</span>
                  <span className="text-xs text-muted-foreground">Overall risk {formatLanePercent(region.overallRisk)}</span>
                </div>
                {shippingModes.map((mode) => {
                  const cell = getLaneCell(rows, region.name, mode, metric);
                  return (
                    <div className="min-w-0" key={mode} role="gridcell">
                      {cell ? (
                        <button
                          aria-label={`${region.name}, ${mode}: ${formatLanePercent(cell.value)}${cell.shipments < LOW_SAMPLE ? ", low sample" : ""}. ${cell.shipments.toLocaleString()} shipments.`}
                          className="flex min-h-20 w-full flex-col items-center justify-center gap-1 p-2 text-center text-white transition-[filter] hover:brightness-110 focus-visible:z-10 focus-visible:outline-2 focus-visible:outline-offset-[-3px] focus-visible:outline-white"
                          style={{ backgroundColor: getLaneColour(cell.value, range.min ?? cell.value, range.max ?? cell.value) }}
                          title={`${cell.shipments.toLocaleString()} shipments`}
                          type="button"
                        >
                          <span className="text-lg font-semibold tabular-nums">{formatLanePercent(cell.value)}</span>
                          {cell.shipments < LOW_SAMPLE ? <span className="rounded bg-black/25 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wide">Low sample</span> : null}
                        </button>
                      ) : (
                        <div className="flex min-h-20 items-center justify-center bg-white/[0.025] p-2 text-sm text-muted-foreground" role="note">No data</div>
                      )}
                    </div>
                  );
                })}
              </div>
            ))}
          </div>

          <div aria-label="Heatmap colour scale" className="flex flex-wrap items-center gap-x-3 gap-y-2 text-xs text-muted-foreground">
            <span>Lower</span>
            <span aria-hidden="true" className="h-2.5 w-36 rounded-full" style={{ background: "linear-gradient(90deg, #166534 0%, #a16207 50%, #991b1b 100%)" }} />
            <span>Higher</span>
            <span className="font-medium text-foreground">Min {range.min === null ? "—" : formatLanePercent(range.min)}</span>
            <span className="font-medium text-foreground">Max {range.max === null ? "—" : formatLanePercent(range.max)}</span>
            <span className="basis-full text-[11px]">Low sample means fewer than {LOW_SAMPLE} shipments.</span>
          </div>
        </div>
      </ChartCard>

      <GlassCard className="p-5 sm:p-6">
        <div className="space-y-1">
          <h2 className="text-base font-semibold text-foreground sm:text-lg">Latest assessment on the map</h2>
          <p className="text-sm leading-6 text-muted-foreground">The route map will appear here in Step 8.</p>
        </div>
        <div className="mt-5 flex min-h-52 items-center justify-center rounded-xl border border-dashed border-white/15 bg-slate-950/20 px-5 text-center text-sm text-muted-foreground" role="status">
          Map placeholder · Complete a shipment assessment to see its route here.
        </div>
      </GlassCard>
    </section>
  );
}
