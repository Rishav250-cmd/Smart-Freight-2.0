"use client";

import { useMutation, useQuery } from "@tanstack/react-query";

import {
  assess,
  getAnalytics,
  getHistory,
  recommend,
  whatif,
  type AnalyticsName,
} from "@/lib/api/client";

export function useAssess() {
  return useMutation({ mutationFn: assess });
}

export function useWhatIf() {
  return useMutation({ mutationFn: whatif });
}

export function useRecommend() {
  return useMutation({ mutationFn: recommend });
}

export function useHistory() {
  return useQuery({
    queryKey: ["history"],
    queryFn: getHistory,
  });
}

export function useAnalytics<Name extends AnalyticsName>(name: Name, enabled = true) {
  return useQuery({
    queryKey: ["analytics", name],
    queryFn: () => getAnalytics(name),
    enabled,
  });
}
