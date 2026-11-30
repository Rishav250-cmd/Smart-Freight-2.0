import Link from "next/link";

import { Button } from "@/components/ui/button";

export function NextSteps() {
  return (
    <div className="flex flex-wrap gap-3">
      <Button render={<Link href="/whatif" />}>Explore what-if scenarios</Button>
      <Button variant="outline" render={<Link href="/analytics" />}>View analytics</Button>
    </div>
  );
}
