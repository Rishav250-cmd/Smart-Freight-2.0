"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";

import { useAssessment } from "@/components/assessment-provider";
import { BreakdownBar } from "@/components/result/BreakdownBar";
import { DelayGauge } from "@/components/result/DelayGauge";
import { ExpectedDelay } from "@/components/result/ExpectedDelay";
import { NextSteps } from "@/components/result/NextSteps";
import { RouteMap } from "@/components/result/RouteMap";
import { RouteSummary } from "@/components/result/RouteSummary";
import { WhyThisScore } from "@/components/result/WhyThisScore";
import { StatusBadge } from "@/components/result/StatusBadge";
import { WeatherChips } from "@/components/result/WeatherChips";
import { GlassCard } from "@/components/glass-card";
import { Button } from "@/components/ui/button";

export default function ResultPage() {
  const router = useRouter();
  const { assessment, clearAssessment, isLoaded } = useAssessment();

  useEffect(() => {
    if (isLoaded && !assessment) router.replace("/");
  }, [assessment, isLoaded, router]);

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "instant" });
  }, []);

  if (!isLoaded || !assessment) {
    return (
      <div className="grid min-h-96 flex-1 place-items-center px-6 text-sm text-muted-foreground" role="status">
        Loading assessment…
      </div>
    );
  }

  const { request, response } = assessment;

  return (
    <section className="mx-auto flex w-full max-w-6xl flex-col gap-8 px-4 py-10 sm:px-6 sm:py-14 lg:px-8">
      <div className="grid items-center gap-7 md:grid-cols-[auto_1fr_auto]">
        <DelayGauge delayPct={response.delay_pct} status={response.status} />
        <div className="space-y-3 text-center md:text-left">
          <p className="text-xs font-semibold tracking-[0.2em] text-primary uppercase">Assessment result</p>
          <h1 className="text-3xl font-semibold tracking-tight text-white sm:text-4xl">
            {request.origin.name} <span className="text-muted-foreground">to</span> {request.destination.name}
          </h1>
          <StatusBadge status={response.status} />
        </div>
        <GlassCard className="p-5 md:min-w-48">
          <ExpectedDelay hours={response.expected_delay_hours} />
        </GlassCard>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <GlassCard className="p-5 sm:p-6">
          <h2 className="mb-5 text-lg font-medium text-white">Risk breakdown</h2>
          <BreakdownBar response={response} />
        </GlassCard>
        <GlassCard className="p-5 sm:p-6">
          <h2 className="mb-5 text-lg font-medium text-white">Route summary</h2>
          <RouteSummary route={response.route} />
        </GlassCard>
      </div>

      <section className="space-y-4" aria-labelledby="weather-heading">
        <div>
          <h2 id="weather-heading" className="text-lg font-medium text-white">Weather along the route</h2>
          <p className="mt-1 text-sm text-muted-foreground">Forecast samples near the origin, middle, and destination.</p>
        </div>
        <WeatherChips points={response.weather_points} />
      </section>

      <div className="grid gap-5 lg:grid-cols-2">
        <RouteMap assessment={assessment} />
        <WhyThisScore factors={response.shap_top5} />
      </div>

      <div className="flex flex-col gap-4 border-t border-white/10 pt-6 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-lg font-medium text-white">Next steps</h2>
          <p className="mt-1 text-sm text-muted-foreground">Explore scenarios or review broader shipment patterns.</p>
        </div>
        <div className="flex flex-wrap gap-3">
          <NextSteps />
          <Button
            variant="outline"
            onClick={() => {
              clearAssessment();
              router.push("/");
            }}
          >
            New assessment
          </Button>
        </div>
      </div>
    </section>
  );
}
