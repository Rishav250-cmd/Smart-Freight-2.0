"use client";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { GlassCard } from "@/components/glass-card";
import { useAssess, useAnalytics } from "@/lib/api/hooks";
import type { AssessRequest } from "@/lib/api/client";

const sampleAssessment: AssessRequest = {
  origin: { name: "Delhi Freight Hub", lat: 28.6139, lng: 77.209 },
  destination: { name: "Chennai Freight Hub", lat: 13.0827, lng: 80.2707 },
  departure_time: "2026-12-03T09:00:00+05:30",
  shipping_mode: "Standard Class",
  scheduled_days: 3,
  quantity: 2,
  order_value: 2499,
  department: "Fitness",
};

function Result({ value, error }: { value: unknown; error: Error | null }) {
  if (error) {
    return <pre className="mt-4 overflow-x-auto rounded-xl bg-red-950/40 p-4 text-xs text-red-100">{error.message}</pre>;
  }
  if (value === undefined) return null;
  return (
    <pre className="mt-4 max-h-96 overflow-auto rounded-xl bg-slate-950/70 p-4 text-xs leading-5 text-slate-200">
      {JSON.stringify(value, null, 2)}
    </pre>
  );
}

export default function ApiDevPage() {
  const assessment = useAssess();
  const analytics = useAnalytics("threshold", false);

  return (
    <section className="mx-auto flex w-full max-w-5xl flex-col gap-8 px-4 py-14 sm:px-6 sm:py-20 lg:px-8">
      <div className="space-y-3">
        <Badge variant="outline" className="border-primary/30 bg-primary/10 text-primary">
          DEV TOOL
        </Badge>
        <h1 className="text-3xl font-semibold tracking-tight text-white sm:text-4xl">
          API mock verification
        </h1>
        <p className="text-base leading-7 text-muted-foreground">
          Temporary development page for checking the MSW assessment and analytics responses.
        </p>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <GlassCard className="p-6 sm:p-7">
          <h2 className="text-lg font-medium text-white">Assess shipment</h2>
          <p className="mt-2 text-sm text-muted-foreground">
            Sends a sample assessment request to <code>/assess</code>.
          </p>
          <Button
            className="mt-5"
            disabled={assessment.isPending}
            onClick={() => assessment.mutate(sampleAssessment)}
          >
            {assessment.isPending ? "Loading assessment…" : "Call /assess"}
          </Button>
          <Result value={assessment.data} error={assessment.error} />
        </GlassCard>

        <GlassCard className="p-6 sm:p-7">
          <h2 className="text-lg font-medium text-white">Threshold analytics</h2>
          <p className="mt-2 text-sm text-muted-foreground">
            Fetches the threshold analytics contract from <code>/analytics/threshold</code>.
          </p>
          <Button
            className="mt-5"
            disabled={analytics.isFetching}
            onClick={() => void analytics.refetch()}
          >
            {analytics.isFetching ? "Loading analytics…" : "Call /analytics/threshold"}
          </Button>
          <Result value={analytics.data} error={analytics.error} />
        </GlassCard>
      </div>
    </section>
  );
}
