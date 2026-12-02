import type { ReactNode } from "react";
import { Info } from "lucide-react";

type InfoNoteProps = {
  children: ReactNode;
};

export function InfoNote({ children }: InfoNoteProps) {
  return (
    <aside className="flex items-start gap-2.5 text-xs leading-5 text-muted-foreground">
      <Info aria-hidden="true" className="mt-0.5 size-3.5 shrink-0 text-primary/80" />
      <p>{children}</p>
    </aside>
  );
}
