const FEATURE_LABELS: Readonly<Record<string, string>> = {
  scheduled_days: "Scheduled Days",
  shipping_mode: "Shipping Mode",
  "shipping_mode_Standard Class": "Shipping Mode: Standard Class",
  route_distance_km: "Route Distance (km)",
  order_value: "Order Value",
  quantity: "Quantity",
  department: "Department",
  weather_severity: "Weather Severity",
  traffic_ratio: "Traffic Ratio",
  customer_segment: "Customer Segment",
  payment_type: "Payment Type",
  product_price: "Product Price",
  discount_rate: "Discount Rate",
  market_region: "Market Region",
  benefit_per_order: "Benefit per Order",
  news_signal: "News Signal",
};

export function getFeatureLabel(feature: string): string {
  const knownLabel = FEATURE_LABELS[feature];
  if (knownLabel) return knownLabel;

  return feature
    .replace(/([a-z0-9])([A-Z])/g, "$1 $2")
    .replace(/[_\s]+/g, " ")
    .trim()
    .replace(/\b[a-z]/g, (letter) => letter.toUpperCase());
}
