"use client";

import { useCallback, useEffect, useState } from "react";

import { ChartCard } from "@/components/charts/chart-card";
import { CalibrationTab } from "@/components/charts/calibration-tab";
import { ImpactTab } from "@/components/charts/impact-tab";
import { InfoNote } from "@/components/charts/info-note";
import { ThresholdTab } from "@/components/charts/threshold-tab";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

const analyticsTabs = [
  {
    id: "threshold",
    label: "Threshold",
    title: "Threshold performance",
    description: "Review precision, recall, and flagged shipment counts across decision thresholds.",
  },
  {
    id: "impact",
    label: "Impact",
    title: "Operational impact",
    description: "Explore estimated breach reduction and savings from the current intervention policy.",
  },
  {
    id: "calibration",
    label: "Calibration",
    title: "Model calibration",
    description: "Compare predicted delay risk with observed late-delivery frequency.",
  },
  {
    id: "feature-importance",
    label: "Feature importance",
    title: "Feature importance",
    description: "See which shipment signals contribute most to aggregate model predictions.",
  },
] as const;

type AnalyticsTabId = (typeof analyticsTabs)[number]["id"];

function isAnalyticsTabId(value: string): value is AnalyticsTabId {
  return analyticsTabs.some((tab) => tab.id === value);
}

function tabFromHash(): AnalyticsTabId {
  const hash = window.location.hash.slice(1);
  return isAnalyticsTabId(hash) ? hash : "threshold";
}

export default function AnalyticsPage() {
  const [activeTab, setActiveTab] = useState<AnalyticsTabId>("threshold");

  useEffect(() => {
    const syncTabFromHash = () => {
      const tab = tabFromHash();
      setActiveTab(tab);
      if (window.location.hash !== `#${tab}`) {
        window.history.replaceState(
          window.history.state,
          "",
          `${window.location.pathname}${window.location.search}#${tab}`,
        );
      }
    };
    syncTabFromHash();
    window.addEventListener("hashchange", syncTabFromHash);
    return () => window.removeEventListener("hashchange", syncTabFromHash);
  }, []);

  const handleTabChange = useCallback((value: string | null) => {
    if (!value || !isAnalyticsTabId(value)) return;

    setActiveTab(value);
    const nextUrl = `${window.location.pathname}${window.location.search}#${value}`;
    window.history.replaceState(window.history.state, "", nextUrl);
  }, []);

  return (
    <section className="mx-auto flex w-full max-w-7xl flex-col gap-7 px-4 py-10 sm:px-6 sm:py-14 lg:px-8">
      <header className="max-w-3xl space-y-3">
        <p className="text-xs font-semibold tracking-[0.18em] text-primary uppercase">Analytics</p>
        <h1 className="text-3xl font-semibold tracking-tight text-foreground sm:text-4xl">
          Delay patterns and model performance
        </h1>
        <p className="text-sm leading-6 text-muted-foreground sm:text-base">
          Review threshold quality, operational impact, calibration, and the signals behind shipment risk.
        </p>
      </header>

      <Tabs className="w-full" value={activeTab} onValueChange={handleTabChange}>
        <TabsList className="h-auto w-full flex-wrap justify-start gap-1 rounded-xl border border-white/10 bg-white/[0.04] p-1 sm:w-fit">
          {analyticsTabs.map((tab) => (
            <TabsTrigger
              className="min-h-9 flex-none px-3 data-active:bg-white/10 data-active:text-white"
              key={tab.id}
              value={tab.id}
            >
              {tab.label}
            </TabsTrigger>
          ))}
        </TabsList>

        {analyticsTabs.map((tab) => (
          <TabsContent className="mt-5" key={tab.id} value={tab.id}>
            {tab.id === "threshold" ? (
              <ThresholdTab />
            ) : tab.id === "impact" ? (
              <ImpactTab />
            ) : tab.id === "calibration" ? (
              <CalibrationTab />
            ) : (
              <ChartCard
                emptySlot={<p>This chart is being prepared. Its data will follow the published API contract.</p>}
                state="empty"
                subtitle={tab.description}
                title={tab.title}
              />
            )}
          </TabsContent>
        ))}
      </Tabs>

      <InfoNote>
        Analytics examples and estimates may be simulated. Chart cards identify sample data and live sources when available.
      </InfoNote>
    </section>
  );
}
