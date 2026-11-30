import { AssessmentForm } from "@/components/AssessmentForm";

export default function Home() {
  return (
    <section className="mx-auto flex w-full max-w-5xl flex-col gap-8 px-4 py-14 sm:px-6 sm:py-20 lg:px-8">
      <div className="max-w-3xl space-y-3">
        <h1 className="text-3xl font-semibold tracking-tight text-white sm:text-5xl sm:leading-tight">
          Know your shipment&apos;s delay risk before it ships
        </h1>
        <p className="text-base leading-7 text-muted-foreground">
          Assess your route with shipment, traffic, and weather context.
        </p>
      </div>
      <AssessmentForm />
    </section>
  );
}
