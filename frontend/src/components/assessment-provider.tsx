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
  clearAssessment: () => void;
  isLoaded: boolean;
};

const AssessmentContext = createContext<AssessmentContextValue | null>(null);

export function AssessmentProvider({ children }: { children: ReactNode }) {
  const [assessment, setAssessment] = useState<AssessmentRecord | null>(null);
  const [isLoaded, setIsLoaded] = useState(false);

  useEffect(() => {
    const restoreTimer = window.setTimeout(() => {
      try {
        const stored = window.sessionStorage.getItem(STORAGE_KEY);
        if (stored) setAssessment(JSON.parse(stored) as AssessmentRecord);
      } catch {
        // Storage may be unavailable in private browsing or restricted contexts.
      }
      setIsLoaded(true);
    }, 0);
    return () => {
      window.clearTimeout(restoreTimer);
    };
  }, []);

  const saveAssessment = useCallback((record: AssessmentRecord) => {
    setAssessment(record);
    setIsLoaded(true);
    try {
      window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify(record));
    } catch {
      // Keep the in-memory result available even if session storage is unavailable.
    }
  }, []);

  const clearAssessment = useCallback(() => {
    setAssessment(null);
    setIsLoaded(true);
    try {
      window.sessionStorage.removeItem(STORAGE_KEY);
    } catch {
      // The in-memory assessment is still cleared if storage is unavailable.
    }
  }, []);

  return (
    <AssessmentContext.Provider value={{ assessment, saveAssessment, clearAssessment, isLoaded }}>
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
