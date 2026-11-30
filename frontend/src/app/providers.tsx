"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import dynamic from "next/dynamic";
import { useState, type ReactNode } from "react";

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

  return (
    <QueryClientProvider client={queryClient}>
      {shouldUseMocks ? <BrowserMockProvider>{children}</BrowserMockProvider> : children}
    </QueryClientProvider>
  );
}
