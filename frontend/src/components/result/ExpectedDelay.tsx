import type { AssessResponse } from "@/lib/api/client";
import { formatMinutes } from "@/lib/format";

export function ExpectedDelay({ hours }: { hours: AssessResponse["expected_delay_hours"] }) {
  return (
    <div>
      <p className="text-xs text-muted-foreground">Expected delay</p>
      <p className="mt-1 text-2xl font-semibold text-white">
        {hours === null ? "Not available" : formatMinutes(hours * 60)}
      </p>
    </div>
  );
}
