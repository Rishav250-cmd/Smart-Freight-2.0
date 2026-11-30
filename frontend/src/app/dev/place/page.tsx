"use client";

import { useState } from "react";

import { GlassCard } from "@/components/glass-card";
import { PlaceInput } from "@/components/PlaceInput";
import type { Place } from "@/lib/cities";

export default function PlaceDevPage() {
  const [origin, setOrigin] = useState<Place | null>(null);
  const [destination, setDestination] = useState<Place | null>(null);

  return (
    <section className="mx-auto flex w-full max-w-3xl flex-col gap-6 px-4 py-10 sm:px-6 sm:py-14 lg:px-8">
      <div>
        <p className="text-xs font-semibold tracking-[0.2em] text-primary uppercase">Development tool</p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight text-white">Place input check</h1>
        <p className="mt-2 text-sm text-muted-foreground">Select two places to inspect the values returned by PlaceInput.</p>
      </div>

      <GlassCard className="space-y-6 p-5 sm:p-7">
        <PlaceInput label="Origin" value={origin} onChange={setOrigin} />
        <PlaceInput label="Destination" value={destination} onChange={setDestination} />
        <div>
          <h2 className="mb-2 text-sm font-medium text-white">Selected values</h2>
          <pre className="overflow-x-auto rounded-xl border border-white/10 bg-slate-950/40 p-4 text-xs leading-5 text-slate-200">
            {JSON.stringify({ origin, destination }, null, 2)}
          </pre>
        </div>
      </GlassCard>
    </section>
  );
}
