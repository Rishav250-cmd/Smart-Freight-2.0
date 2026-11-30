"use client";

import { useEffect, useState, type ReactNode } from "react";

type MockProviderProps = {
  children: ReactNode;
};

let workerStartPromise: Promise<void> | null = null;

function startMockWorker() {
  if (!workerStartPromise) {
    workerStartPromise = import("@/mocks/browser")
      .then(({ worker }) => worker.start({ onUnhandledFrame: "bypass" }))
      .then(() => undefined)
      .catch((error: unknown) => {
        workerStartPromise = null;
        throw error;
      });
  }

  return workerStartPromise;
}

export function MockProvider({ children }: MockProviderProps) {
  const shouldUseMocks = process.env.NEXT_PUBLIC_USE_MOCK === "true";
  const [state, setState] = useState<"loading" | "ready" | "error">(
    shouldUseMocks ? "loading" : "ready",
  );

  useEffect(() => {
    if (!shouldUseMocks) return;

    let isCurrent = true;
    void startMockWorker()
      .then(() => {
        if (isCurrent) setState("ready");
      })
      .catch((error: unknown) => {
        console.error("Could not start the MSW browser worker.", error);
        if (isCurrent) setState("error");
      });

    return () => {
      isCurrent = false;
    };
  }, [shouldUseMocks]);

  if (state === "loading") {
    return (
      <div className="grid min-h-screen place-items-center px-6 text-sm text-muted-foreground" role="status">
        Starting local API mocks…
      </div>
    );
  }

  if (state === "error") {
    return (
      <div className="grid min-h-screen place-items-center px-6 text-sm text-destructive" role="alert">
        Local API mocks could not start. Check that the MSW service worker is available.
      </div>
    );
  }

  return children;
}
