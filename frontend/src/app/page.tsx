"use client";

import { useState } from "react";

import { GlassCard } from "@/components/glass-card";
import { PlaceInput } from "@/components/PlaceInput";
import type { Place } from "@/lib/cities";

export default function Home() {
  const [origin, setOrigin] = useState<Place | null>(null);
  const [destination, setDestination] = useState<Place | null>(null);

  return (
    <section className="mx-auto flex w-full max-w-5xl flex-col gap-8 px-4 py-14 sm:px-6 sm:py-20 lg:px-8">
      <div className="max-w-2xl space-y-3">
        <p className="text-xs font-semibold tracking-[0.2em] text-primary uppercase">
          Shipment delay assessment
        </p>
        <h1 className="text-3xl font-semibold tracking-tight text-white sm:text-4xl">
          Start with your route.
        </h1>
        <p className="text-base leading-7 text-muted-foreground">
          Choose an origin and destination to begin assessing a shipment.
        </p>
      </div>

      <GlassCard className="p-6 sm:p-8">
        <div className="grid gap-6 md:grid-cols-2">
          <PlaceInput
            id="shipment-origin"
            label="Origin"
            placeholder="Search origin city"
            value={origin}
            onChange={setOrigin}
          />
          <PlaceInput
            id="shipment-destination"
            label="Destination"
            placeholder="Search destination city"
            value={destination}
            onChange={setDestination}
          />
        </div>
        <p className="mt-6 text-sm text-muted-foreground" aria-live="polite">
          {origin && destination
            ? "Origin and destination selected."
            : "Select both locations to continue."}
        </p>
      </GlassCard>
    </section>
  );
}
