import { Badge } from "@/components/ui/badge";
import type { DataSource } from "@/lib/api/client";

type DataSourceBadgeProps = {
  source: DataSource;
};

export function DataSourceBadge({ source }: DataSourceBadgeProps) {
  const isMock = source === "mock";

  return (
    <Badge
      variant="outline"
      className={
        isMock
          ? "border-status-caution/35 bg-status-caution/10 text-status-caution"
          : "border-status-stable/35 bg-status-stable/10 text-status-stable"
      }
    >
      {isMock ? "Sample data" : "Live"}
    </Badge>
  );
}
