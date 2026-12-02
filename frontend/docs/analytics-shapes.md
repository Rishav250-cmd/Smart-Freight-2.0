# Analytics contract shapes

This page records the shapes from `../contracts` checked on 2026-12-02. The
analytics JSON files are example payloads; their array lengths describe the
current examples and are not necessarily API limits.

## `analytics.threshold.json`

Top-level keys, in file order: `thresholds`, `precision`, `recall`, `f1`,
`flagged`, `score_histogram`.

| Array | Length |
| --- | ---: |
| `thresholds` | 5 |
| `precision` | 5 |
| `recall` | 5 |
| `f1` | 5 |
| `flagged` | 5 |
| `score_histogram.bins` | 5 |
| `score_histogram.late` | 5 |
| `score_histogram.on_time` | 5 |

The histogram's `bins` values are `[0.1, 0.3, 0.5, 0.7, 0.9]`. Counts in
`late` and `on_time` align one-for-one with those values. The contract calls
these values `bins` but does not define whether they are bin centres, lower
edges, or another representative value. Treat that interpretation as
ambiguous; do not infer edges from the example.

## `analytics.impact.json`

Top-level keys, in file order: `assumed_penalty_per_breach`,
`breaches_before`, `breaches_after`, `saved`, `is_simulation`. No top-level
arrays.

## `analytics.lanes.json`

The top-level value is an array with 5 rows. There are no object-level
top-level keys. Each row has keys `region`, `shipping_mode`, `late_rate`,
`avg_predicted_risk`, `n`.

## `analytics.shap.json`

The top-level value is an array with 15 rows. There are no object-level
top-level keys. Each row has keys `feature`, `mean_abs_shap`.

## `analytics.calibration.json`

Top-level keys, in file order: `bin_mean_predicted`,
`bin_fraction_positive`, `brier`.

| Array | Length |
| --- | ---: |
| `bin_mean_predicted` | 10 |
| `bin_fraction_positive` | 10 |

The two arrays are paired by position in the example. The contract does not
specify bin boundaries or how empty bins would be represented.

## `assess.response.json` fields

`shap_top5` is an array of 5 objects, each with `feature` and `impact`:

1. `scheduled_days`: 18.4
2. `route_distance_km`: 14.7
3. `shipping_mode_Standard Class`: 11.2
4. `weather_severity`: 8
5. `traffic_ratio`: 6

`route` has keys `distance_km`, `normal_min`, `traffic_min`,
`traffic_ratio`, `polyline`, `source`. `route.polyline` is the string
``{ssmDg{fvMnuwGka{C~dzD{ba@~x`QvluCb|{KogfI~o}UjntBjhgY_m{I`` and
`route.source` is `osrm`. The schema only types `polyline` as a string; its
encoding and coordinate order are not specified in the contract.
