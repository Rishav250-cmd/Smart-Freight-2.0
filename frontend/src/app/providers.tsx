"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { APIProvider } from "@vis.gl/react-google-maps";
import dynamic from "next/dynamic";
import { useState, type ReactNode } from "react";

import { AssessmentProvider } from "@/components/assessment-provider";
import { Toaster } from "@/components/ui/sonner";

const BrowserMockProvider = dynamic(
  () => import("@/components/mock-provider").then((module) => module.MockProvider),
  {
    ssr: false,
    loading: () => (
      <div className="grid min-h-screen place-items-center px-6 text-sm text-muted-foreground" role="status">
        Starting local API mocks…
      </div>
    ),
  },
);

type ProvidersProps = {
  children: ReactNode;
};

export function Providers({ children }: ProvidersProps) {
  const shouldUseMocks = process.env.NEXT_PUBLIC_USE_MOCK === "true";
  const googleMapsKey = process.env.NEXT_PUBLIC_GOOGLE_MAPS_BROWSER_KEY?.trim();
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 30_000,
            refetchOnWindowFocus: false,
          },
        },
      }),
  );
  const app = shouldUseMocks ? <BrowserMockProvider>{children}</BrowserMockProvider> : children;

  return (
    <AssessmentProvider>
      <QueryClientProvider client={queryClient}>
        {googleMapsKey ? (
          <APIProvider apiKey={googleMapsKey} libraries={["places"]}>
            {app}
          </APIProvider>
        ) : (
          app
        )}
        <Toaster />
      </QueryClientProvider>
    </AssessmentProvider>
  );
}
