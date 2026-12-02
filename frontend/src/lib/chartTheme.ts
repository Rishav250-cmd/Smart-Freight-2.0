import type { CSSProperties } from "react";

export const chartTheme = {
  colors: {
    background: "#101827",
    grid: "rgba(203, 213, 225, 0.14)",
    text: "#e2e8f0",
    muted: "#94a3b8",
    primary: "#67e8f9",
    series: ["#67e8f9", "#a78bfa", "#34d399", "#fbbf24", "#fb7185"],
  },
  status: {
    stable: "#34d399",
    caution: "#fbbf24",
    critical: "#fb7185",
  },
  tooltip: {
    contentStyle: {
      backgroundColor: "rgba(15, 23, 42, 0.96)",
      border: "1px solid rgba(148, 163, 184, 0.24)",
      borderRadius: "0.75rem",
      boxShadow: "0 16px 36px rgba(0, 0, 0, 0.35)",
      color: "#e2e8f0",
      padding: "0.75rem 0.875rem",
    } satisfies CSSProperties,
    labelStyle: {
      color: "#f8fafc",
      fontWeight: 600,
      marginBottom: "0.25rem",
    } satisfies CSSProperties,
    itemStyle: {
      color: "#cbd5e1",
      fontSize: "0.75rem",
    } satisfies CSSProperties,
    cursor: { fill: "rgba(148, 163, 184, 0.1)" },
  },
} as const;
