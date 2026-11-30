import { GlassCard } from "@/components/glass-card";
import type { AssessResponse } from "@/lib/api/client";

export function RouteMapPlaceholder({ route }: { route: AssessResponse["route"] }) {
  return (
    <GlassCard className="flex min-h-64 flex-col justify-between overflow-hidden p-5 sm:p-6">
      <div>
        <p className="text-sm font-medium text-white">Route map</p>
        <p className="mt-1 text-sm text-muted-foreground">Map coming Day 2</p>
      </div>
      <div className="grid min-h-32 place-items-center rounded-xl border border-dashed border-white/12 bg-slate-950/20">
        <div className="text-center">
          <div className="mx-auto mb-3 flex items-center gap-2 text-primary" aria-hidden="true">
            <span className="size-2 rounded-full bg-primary" />
            <span className="h-px w-20 border-t border-dashed border-primary/60" />
            <span className="size-2 rounded-full bg-primary/60" />
          </div>
          <p className="text-xs text-muted-foreground">Polyline length: {route.polyline.length} characters</p>
        </div>
      </div>
    </GlassCard>
  );
}
