const inrFormatter = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 2,
});

const numberFormatter = new Intl.NumberFormat("en-IN", {
  maximumFractionDigits: 1,
});

export function formatINR(amount: number): string {
  return inrFormatter.format(amount);
}

/** Formats percentage points, such as 12.5 as "12.5%". */
export function formatPercent(value: number): string {
  return `${numberFormatter.format(value)}%`;
}

export function formatMinutes(minutes: number): string {
  const roundedMinutes = Math.round(Math.abs(minutes));
  const hours = Math.floor(roundedMinutes / 60);
  const remainder = roundedMinutes % 60;
  const sign = minutes < 0 ? "−" : "";

  if (hours === 0) {
    return `${sign}${remainder} min`;
  }
  if (remainder === 0) {
    return `${sign}${hours} h`;
  }
  return `${sign}${hours} h ${remainder} min`;
}

export function formatDistanceKm(distanceKm: number): string {
  return `${numberFormatter.format(distanceKm)} km`;
}
