"use client";

import { useMapsLibrary } from "@vis.gl/react-google-maps";
import { X } from "lucide-react";
import { useCallback, useEffect, useId, useRef, useState, type KeyboardEvent } from "react";

import { Label } from "@/components/ui/label";
import { Input } from "@/components/ui/input";
import { indianCities, type Place } from "@/lib/cities";
import { cn } from "@/lib/utils";

type PlaceInputProps = {
  value: Place | null;
  onChange: (place: Place | null) => void;
  label?: string;
  placeholder?: string;
  disabled?: boolean;
  id?: string;
};

type PlaceOption = {
  id: string;
  label: string;
  description?: string;
  select: () => Promise<Place> | Place;
};

type PlacePickerProps = PlaceInputProps & {
  options: PlaceOption[] | ((query: string) => PlaceOption[]);
  onSearch?: (query: string) => void;
  loading?: boolean;
  error?: string | null;
  hint?: string;
  onSelectionError?: () => void;
};

const hasGoogleMapsKey = Boolean(process.env.NEXT_PUBLIC_GOOGLE_MAPS_BROWSER_KEY?.trim());

export function PlaceInput(props: PlaceInputProps) {
  return hasGoogleMapsKey ? <GooglePlaceInput {...props} /> : <CityPlaceInput {...props} />;
}

function CityPlaceInput(props: PlaceInputProps) {
  const getOptions = (query: string) => {
    const needle = query.trim().toLocaleLowerCase("en-IN");
    return indianCities
      .filter((city) => city.name.toLocaleLowerCase("en-IN").includes(needle))
      .map((city) => ({
        id: city.name,
        label: city.name,
        description: "India",
        select: () => city,
      }));
  };

  return (
    <PlacePicker
      {...props}
      options={getOptions}
      hint="Maps key not set, using built-in cities"
    />
  );
}

function GooglePlaceInput(props: PlaceInputProps) {
  const places = useMapsLibrary("places");
  const [query, setQuery] = useState("");
  const [options, setOptions] = useState<PlaceOption[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const sessionToken = useRef<google.maps.places.AutocompleteSessionToken | null>(null);

  useEffect(() => {
    if (!places || query.trim().length < 2) return;

    let isCurrent = true;
    const input = query.trim();

    const timeout = window.setTimeout(async () => {
      try {
        sessionToken.current ??= new places.AutocompleteSessionToken();
        const { suggestions } = await places.AutocompleteSuggestion.fetchAutocompleteSuggestions({
          input,
          includedRegionCodes: ["in"],
          language: "en",
          sessionToken: sessionToken.current,
        });

        const nextOptions = suggestions.flatMap((suggestion) => {
          const prediction = suggestion.placePrediction;
          if (!prediction) return [];

          return [{
            id: prediction.placeId,
            label: prediction.text.text,
            description: prediction.secondaryText?.text,
            select: async (): Promise<Place> => {
              const place = prediction.toPlace();
              await place.fetchFields({ fields: ["displayName", "location"] });
              if (!place.location) {
                throw new Error("Google Places did not return coordinates for this result.");
              }
              return {
                name: place.displayName || prediction.text.text,
                lat: place.location.lat(),
                lng: place.location.lng(),
              };
            },
          }];
        });

        if (isCurrent) setOptions(nextOptions);
      } catch {
        if (isCurrent) {
          setOptions([]);
          setError("Places suggestions could not be loaded. Check the Maps key and Places API access.");
        }
      } finally {
        if (isCurrent) setLoading(false);
      }
    }, 250);

    return () => {
      isCurrent = false;
      window.clearTimeout(timeout);
    };
  }, [places, query]);

  const handleSearch = useCallback((nextQuery: string) => {
    setQuery(nextQuery);
    setError(null);
    setOptions([]);
    setLoading(nextQuery.trim().length >= 2);
    if (!nextQuery.trim()) sessionToken.current = null;
  }, []);

  return (
    <PlacePicker
      {...props}
      options={options}
      loading={loading || !places}
      error={error}
      hint={!places ? "Loading Google Places…" : undefined}
      onSearch={handleSearch}
      onSelectionError={() => setError("The selected place could not be loaded. Please choose another result.")}
    />
  );
}

function PlacePicker({
  value,
  onChange,
  label = "Place",
  placeholder = "Search for a city or place",
  disabled = false,
  id: providedId,
  options: optionsSource,
  onSearch,
  loading = false,
  error,
  hint,
  onSelectionError,
}: PlacePickerProps) {
  const generatedId = useId();
  const id = providedId ?? `place-${generatedId.replaceAll(":", "")}`;
  const listId = `${id}-suggestions`;
  const [query, setQuery] = useState(value?.name ?? "");
  const [open, setOpen] = useState(false);
  const [activeIndex, setActiveIndex] = useState(-1);
  const skipValueSync = useRef(false);
  const options = typeof optionsSource === "function" ? optionsSource(query) : optionsSource;

  useEffect(() => {
    if (skipValueSync.current) {
      skipValueSync.current = false;
      return;
    }
    setQuery(value?.name ?? "");
    setOpen(false);
    onSearch?.("");
  }, [onSearch, value?.name]);

  const activeOptionIndex = options.length > 0 ? Math.min(activeIndex, options.length - 1) : -1;

  const changeQuery = (nextQuery: string) => {
    if (value) skipValueSync.current = true;
    setQuery(nextQuery);
    onSearch?.(nextQuery);
    setOpen(true);
    setActiveIndex(-1);
    if (value) onChange(null);
  };

  const clear = () => {
    if (value) skipValueSync.current = true;
    setQuery("");
    onSearch?.("");
    setOpen(false);
    setActiveIndex(-1);
    onChange(null);
  };

  const selectOption = async (index: number) => {
    const option = options[index];
    if (!option) return;
    try {
      const place = await option.select();
      skipValueSync.current = false;
      setQuery(place.name);
      setOpen(false);
      onSearch?.("");
      onChange(place);
    } catch {
      onSelectionError?.();
    }
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLInputElement>) => {
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setOpen(true);
      if (options.length) {
        setActiveIndex((index) => (index < 0 ? 0 : Math.min(index + 1, options.length - 1)));
      }
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setOpen(true);
      if (options.length) {
        setActiveIndex((index) => (index <= 0 ? options.length - 1 : index - 1));
      }
    } else if (event.key === "Enter" && open && options.length > 0) {
      event.preventDefault();
      void selectOption(activeOptionIndex < 0 ? 0 : activeOptionIndex);
    } else if (event.key === "Escape") {
      setOpen(false);
    }
  };

  const expanded = open && !disabled;
  const describedBy = [hint ? `${id}-hint` : null, error ? `${id}-error` : null]
    .filter(Boolean)
    .join(" ") || undefined;

  return (
    <div className="w-full">
      <Label htmlFor={id} className="text-sm text-foreground">{label}</Label>
      <div className="relative mt-2">
        <Input
          id={id}
          type="text"
          role="combobox"
          aria-autocomplete="list"
          aria-expanded={expanded}
          aria-controls={listId}
          aria-activedescendant={expanded && options[activeOptionIndex] ? `${listId}-${activeOptionIndex}` : undefined}
          aria-invalid={Boolean(error)}
          aria-describedby={describedBy}
          autoComplete="off"
          disabled={disabled}
          placeholder={placeholder}
          value={query}
          className={cn("h-11 border-white/12 bg-slate-950/35 pr-11", error && "border-destructive")}
          onFocus={() => setOpen(true)}
          onBlur={() => setOpen(false)}
          onChange={(event) => changeQuery(event.currentTarget.value)}
          onKeyDown={handleKeyDown}
        />
        {(query || value) && !disabled && (
          <button
            type="button"
            aria-label={`Clear ${label.toLocaleLowerCase("en-IN")}`}
            className="absolute top-1/2 right-2 grid size-7 -translate-y-1/2 place-items-center rounded-md text-muted-foreground transition-colors hover:bg-white/10 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            onMouseDown={(event) => event.preventDefault()}
            onClick={clear}
          >
            <X aria-hidden="true" className="size-4" />
          </button>
        )}

        {expanded && (
          <div
            id={listId}
            role="listbox"
            aria-label={`${label} suggestions`}
            className="absolute z-30 mt-2 max-h-64 w-full overflow-y-auto rounded-xl border border-white/12 bg-slate-950/95 p-1.5 shadow-2xl backdrop-blur-xl"
          >
            {options.length > 0 ? options.map((option, index) => (
              <div
                id={`${listId}-${index}`}
                key={option.id}
                role="option"
                aria-selected={index === activeOptionIndex}
                className={cn(
                  "cursor-pointer rounded-lg px-3 py-2.5 text-sm outline-none",
                  index === activeOptionIndex ? "bg-white/10 text-white" : "text-slate-200 hover:bg-white/6",
                )}
                onMouseDown={(event) => event.preventDefault()}
                onMouseEnter={() => setActiveIndex(index)}
                onClick={() => void selectOption(index)}
              >
                <span className="block">{option.label}</span>
                {option.description && (
                  <span className="mt-0.5 block text-xs text-muted-foreground">{option.description}</span>
                )}
              </div>
            )) : (
              <p className="px-3 py-2.5 text-sm text-muted-foreground" role="status">
                {loading ? "Searching places…" : query.trim() ? "No matching places found." : "Start typing to search."}
              </p>
            )}
          </div>
        )}
      </div>
      {hint && <p id={`${id}-hint`} className="mt-2 text-xs text-muted-foreground">{hint}</p>}
      {error && <p id={`${id}-error`} className="mt-2 text-xs text-destructive" role="alert">{error}</p>}
    </div>
  );
}
