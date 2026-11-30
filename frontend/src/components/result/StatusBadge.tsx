import { Badge } from "@/components/ui/badge";
import type { AssessResponse } from "@/lib/api/client";
import { cn } from "@/lib/utils";

const styles = {
  stable: "border-status-stable/30 bg-status-stable/10 text-status-stable",
  caution: "border-status-caution/30 bg-status-caution/10 text-status-caution",
  critical: "border-status-critical/30 bg-status-critical/10 text-status-critical",
} satisfies Record<AssessResponse["status"], string>;

export function StatusBadge({ status }: { status: AssessResponse["status"] }) {
  return (
    <Badge variant="outline" className={cn("h-auto px-3 py-1 text-sm font-medium capitalize", styles[status])}>
      {status}
    </Badge>
  );
}
