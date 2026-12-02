"use client";

import { Slider as SliderPrimitive } from "@base-ui/react/slider";

import { cn } from "@/lib/utils";

type SliderProps = SliderPrimitive.Root.Props<number>;

function Slider({ className, ...props }: SliderProps) {
  const ariaLabel = props["aria-label"];

  return (
    <SliderPrimitive.Root
      className={cn("group flex w-full touch-none flex-col gap-2 data-disabled:opacity-50", className)}
      {...props}
    >
      <SliderPrimitive.Control className="relative flex h-5 w-full items-center">
        <SliderPrimitive.Track className="relative h-1.5 w-full grow overflow-hidden rounded-full bg-white/15">
          <SliderPrimitive.Indicator className="absolute h-full bg-primary" />
        </SliderPrimitive.Track>
        <SliderPrimitive.Thumb
          aria-label={ariaLabel}
          className="block size-4 rounded-full border-2 border-primary bg-background shadow-md outline-none transition-[box-shadow] hover:shadow-primary/30 focus-visible:ring-4 focus-visible:ring-primary/25 data-dragging:shadow-lg"
          getAriaValueText={(_formattedValue, value) => `${Math.round(value * 100)} percent`}
        />
      </SliderPrimitive.Control>
    </SliderPrimitive.Root>
  );
}

export { Slider };
