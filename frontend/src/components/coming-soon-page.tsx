import { GlassCard } from "@/components/glass-card";

type ComingSoonPageProps = {
  title: string;
  description: string;
};

export function ComingSoonPage({ title, description }: ComingSoonPageProps) {
  return (
    <section className="mx-auto flex w-full max-w-5xl flex-col gap-8 px-4 py-14 sm:px-6 sm:py-20 lg:px-8">
      <div className="max-w-2xl space-y-3">
        <p className="text-xs font-semibold tracking-[0.2em] text-primary uppercase">SmartFreight</p>
        <h1 className="text-3xl font-semibold tracking-tight text-white sm:text-4xl">{title}</h1>
        <p className="text-base leading-7 text-muted-foreground">{description}</p>
      </div>
      <GlassCard className="flex min-h-36 items-center px-6 py-7 sm:px-8">
        <div>
          <p className="text-sm font-medium text-white">Coming Day 2</p>
          <p className="mt-1 text-sm text-muted-foreground">
            This workspace is being prepared for the next delivery milestone.
          </p>
        </div>
      </GlassCard>
    </section>
  );
}
