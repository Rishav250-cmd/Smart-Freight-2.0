"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { Controller, useForm, type FieldPath } from "react-hook-form";
import { toast } from "sonner";
import { z } from "zod";
import { LoaderCircle } from "lucide-react";

import { useAssessment } from "@/components/assessment-provider";
import { GlassCard } from "@/components/glass-card";
import { PlaceInput } from "@/components/PlaceInput";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { ApiError, type AssessRequest } from "@/lib/api/client";
import { useAssess } from "@/lib/api/hooks";
import { type Place } from "@/lib/cities";

const SHIPPING_MODES = [
  "Standard Class",
  "Second Class",
  "First Class",
  "Same Day",
] as const satisfies readonly AssessRequest["shipping_mode"][];

const placeSchema = z.object({
  name: z.string().trim().min(1, "Choose a location."),
  lat: z.number(),
  lng: z.number(),
});

const selectedPlaceSchema = placeSchema.nullable().refine(
  (place): place is Place => place !== null,
  "Choose a location.",
);

const assessmentSchema = z.object({
  origin: selectedPlaceSchema,
  destination: selectedPlaceSchema,
  departure_time: z
    .string()
    .min(1, "Choose a departure time.")
    .refine((value) => !Number.isNaN(new Date(value).getTime()), "Enter a valid departure time."),
  shipping_mode: z.enum(SHIPPING_MODES),
  scheduled_days: z.number().int("Enter a whole number of days.").min(1, "At least 1 day is required."),
  quantity: z.number().int("Enter a whole number.").min(1, "Quantity must be at least 1."),
  order_value: z.number().min(0, "Order value cannot be negative."),
  department: z.string().trim().min(1, "Enter a department."),
}).superRefine((values, context) => {
  if (!values.origin || !values.destination) return;

  if (
    values.origin.lat === values.destination.lat &&
    values.origin.lng === values.destination.lng
  ) {
    context.addIssue({
      code: "custom",
      path: ["destination"],
      message: "Origin and destination must be different.",
    });
  }
});

type AssessmentFormInput = z.input<typeof assessmentSchema>;
type AssessmentFormValues = z.output<typeof assessmentSchema>;

const assessmentFields = new Set([
  "origin",
  "destination",
  "departure_time",
  "shipping_mode",
  "scheduled_days",
  "quantity",
  "order_value",
  "department",
]);

function localDateTimeNow() {
  const now = new Date();
  now.setMinutes(now.getMinutes() - now.getTimezoneOffset());
  return now.toISOString().slice(0, 16);
}

function mapApiValidationErrors(
  detail: unknown,
  setError: (name: FieldPath<AssessmentFormInput>, error: { type: string; message: string }) => void,
) {
  if (!Array.isArray(detail)) return;

  for (const item of detail) {
    if (typeof item !== "object" || item === null) continue;
    const validationError = item as { loc?: unknown; msg?: unknown };
    if (!Array.isArray(validationError.loc)) continue;

    const fieldName = validationError.loc.find(
      (part): part is string => typeof part === "string" && assessmentFields.has(part),
    );
    if (fieldName) {
      setError(fieldName as FieldPath<AssessmentFormInput>, {
        type: "server",
        message: typeof validationError.msg === "string" ? validationError.msg : "Invalid value.",
      });
    }
  }
}

function FieldError({ message }: { message?: string }) {
  if (!message) return null;
  return <p className="mt-1.5 text-xs text-destructive" role="alert">{message}</p>;
}

export function AssessmentForm() {
  const router = useRouter();
  const mutation = useAssess();
  const { saveAssessment } = useAssessment();
  const form = useForm<AssessmentFormInput, undefined, AssessmentFormValues>({
    resolver: zodResolver(assessmentSchema),
    defaultValues: {
      origin: null,
      destination: null,
      departure_time: "",
      shipping_mode: "Standard Class",
      scheduled_days: 1,
      quantity: 1,
      order_value: 0,
      department: "",
    },
  });
  const {
    control,
    formState: { errors },
    handleSubmit,
    register,
    reset,
    setError,
    setValue,
  } = form;

  useEffect(() => {
    setValue("departure_time", localDateTimeNow());
  }, [setValue]);

  const onSubmit = async (values: AssessmentFormValues) => {
    const request: AssessRequest = {
      ...values,
      departure_time: new Date(values.departure_time).toISOString(),
    };

    try {
      const response = await mutation.mutateAsync(request);
      saveAssessment({ request, response });
      router.push("/result");
    } catch (error) {
      if (error instanceof ApiError) {
        if (error.status === 422) mapApiValidationErrors(error.detail, setError);
        toast.error(error.message);
      } else {
        toast.error(error instanceof Error ? error.message : "Unable to assess this shipment.");
      }
    }
  };

  const fillSample = () => {
    reset({
      origin: { name: "Delhi", lat: 28.6139, lng: 77.209 },
      destination: { name: "Chennai", lat: 13.0827, lng: 80.2707 },
      departure_time: localDateTimeNow(),
      shipping_mode: "Standard Class",
      scheduled_days: 4,
      quantity: 1,
      order_value: 1000,
      department: "Fitness",
    });
  };

  return (
    <GlassCard className="w-full p-5 sm:p-7">
      <form className="space-y-6" noValidate onSubmit={handleSubmit(onSubmit)}>
        <div className="grid gap-5 md:grid-cols-2">
          <Controller
            control={control}
            name="origin"
            render={({ field }) => (
              <div>
                <PlaceInput
                  id="assessment-origin"
                  label="Origin"
                  placeholder="Search origin city"
                  value={field.value}
                  onChange={field.onChange}
                />
                <FieldError message={errors.origin?.message} />
              </div>
            )}
          />
          <Controller
            control={control}
            name="destination"
            render={({ field }) => (
              <div>
                <PlaceInput
                  id="assessment-destination"
                  label="Destination"
                  placeholder="Search destination city"
                  value={field.value}
                  onChange={field.onChange}
                />
                <FieldError message={errors.destination?.message} />
              </div>
            )}
          />
        </div>

        <div className="grid gap-5 md:grid-cols-2">
          <div>
            <Label htmlFor="assessment-departure">Departure time</Label>
            <Input
              id="assessment-departure"
              type="datetime-local"
              aria-invalid={Boolean(errors.departure_time)}
              className="mt-2 h-11 border-white/12 bg-slate-950/35"
              {...register("departure_time")}
            />
            <FieldError message={errors.departure_time?.message} />
          </div>

          <Controller
            control={control}
            name="shipping_mode"
            render={({ field }) => (
              <div>
                <Label htmlFor="assessment-shipping-mode">Shipping mode</Label>
                <Select value={field.value} onValueChange={(value) => value && field.onChange(value)}>
                  <SelectTrigger
                    id="assessment-shipping-mode"
                    aria-invalid={Boolean(errors.shipping_mode)}
                    className="mt-2 h-11 w-full border-white/12 bg-slate-950/35"
                  >
                    <SelectValue placeholder="Select shipping mode" />
                  </SelectTrigger>
                  <SelectContent>
                    {SHIPPING_MODES.map((mode) => (
                      <SelectItem key={mode} value={mode}>{mode}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                <FieldError message={errors.shipping_mode?.message} />
              </div>
            )}
          />
        </div>

        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <Label htmlFor="assessment-scheduled-days">Scheduled days</Label>
            <Input
              id="assessment-scheduled-days"
              type="number"
              min={1}
              step={1}
              aria-invalid={Boolean(errors.scheduled_days)}
              className="mt-2 h-11 border-white/12 bg-slate-950/35"
              {...register("scheduled_days", { valueAsNumber: true })}
            />
            <FieldError message={errors.scheduled_days?.message} />
          </div>
          <div>
            <Label htmlFor="assessment-quantity">Quantity</Label>
            <Input
              id="assessment-quantity"
              type="number"
              min={1}
              step={1}
              aria-invalid={Boolean(errors.quantity)}
              className="mt-2 h-11 border-white/12 bg-slate-950/35"
              {...register("quantity", { valueAsNumber: true })}
            />
            <FieldError message={errors.quantity?.message} />
          </div>
          <div>
            <Label htmlFor="assessment-order-value">Order value (INR)</Label>
            <Input
              id="assessment-order-value"
              type="number"
              min={0}
              step="0.01"
              aria-invalid={Boolean(errors.order_value)}
              className="mt-2 h-11 border-white/12 bg-slate-950/35"
              {...register("order_value", { valueAsNumber: true })}
            />
            <FieldError message={errors.order_value?.message} />
          </div>
          <div>
            {/* TODO: Replace this text input with a select when feature_schema.json provides allowed department values. */}
            <Label htmlFor="assessment-department">Department</Label>
            <Input
              id="assessment-department"
              type="text"
              aria-invalid={Boolean(errors.department)}
              className="mt-2 h-11 border-white/12 bg-slate-950/35"
              placeholder="Enter department"
              {...register("department")}
            />
            <FieldError message={errors.department?.message} />
          </div>
        </div>

        <div className="flex flex-col gap-3 border-t border-white/10 pt-5 sm:flex-row sm:items-center sm:justify-between">
          {process.env.NODE_ENV !== "production" && (
            <Button type="button" variant="outline" onClick={fillSample}>
              Fill sample
            </Button>
          )}
          <Button type="submit" size="lg" className="sm:ml-auto" disabled={mutation.isPending}>
            {mutation.isPending ? (
              <>
                <LoaderCircle aria-hidden="true" className="animate-spin" />
                <span>Analysing route, traffic and weather...</span>
              </>
            ) : (
              "Assess shipment"
            )}
          </Button>
        </div>
      </form>
    </GlassCard>
  );
}
