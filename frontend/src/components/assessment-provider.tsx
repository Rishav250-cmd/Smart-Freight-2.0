"use client";

import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";

import type { AssessRequest, AssessResponse } from "@/lib/api/client";

const STORAGE_KEY = "smartfreight:last-assessment";

export type AssessmentRecord = {
  request: AssessRequest;
  response: AssessResponse;
};

type AssessmentContextValue = {
  assessment: AssessmentRecord | null;
  saveAssessment: (record: AssessmentRecord) => void;
};

const AssessmentContext = createContext<AssessmentContextValue | null>(null);

export function AssessmentProvider({ children }: { children: ReactNode }) {
  const [assessment, setAssessment] = useState<AssessmentRecord | null>(null);

  useEffect(() => {
    let restoreTimer: number | undefined;
    try {
      const stored = window.sessionStorage.getItem(STORAGE_KEY);
      if (stored) {
        const restored = JSON.parse(stored) as AssessmentRecord;
        restoreTimer = window.setTimeout(() => setAssessment(restored), 0);
      }
    } catch {
      // Storage may be unavailable in private browsing or restricted contexts.
    }
    return () => {
      if (restoreTimer !== undefined) window.clearTimeout(restoreTimer);
    };
  }, []);

  const saveAssessment = useCallback((record: AssessmentRecord) => {
    setAssessment(record);
    try {
      window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify(record));
    } catch {
      // Keep the in-memory result available even if session storage is unavailable.
    }
  }, []);

  return (
    <AssessmentContext.Provider value={{ assessment, saveAssessment }}>
      {children}
    </AssessmentContext.Provider>
  );
}

export function useAssessment() {
  const context = useContext(AssessmentContext);
  if (!context) {
    throw new Error("useAssessment must be used within an AssessmentProvider.");
  }
  return context;
}
