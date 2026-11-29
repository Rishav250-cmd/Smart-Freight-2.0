"""
data_cleaning.py — DataCo cleaning pipeline for SmartFreight.

Locked design rules:
  1. Base model trains on DataCo ONLY.
     Weather and traffic are applied as rule-based context-layer
     adjustments at inference time. They are NOT training features
     because DataCo has no columns for them.

  2. Any column known only AFTER delivery is leakage and must be
     dropped BEFORE feature construction. Including it would let
     the model trivially reconstruct the target.

  3. Rows with invalid targets, missing order dates, or canceled
     shipments are dropped and COUNTED. Outliers are clipped and
     FLAGGED, not dropped.

  4. Every drop and every flag is reported in a machine-readable
     dict so the final report can state exactly what happened to
     the data.

Interface:
    df, report = load_and_validate("data/DataCoSupplyChainDataset.csv")
    X, y, num_cols, cat_cols = build_features(df)
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Column groups
# ---------------------------------------------------------------------------
REQUIRED_RAW_COLS = [
    "order date (DateOrders)",
    "Days for shipment (scheduled)",
    "Days for shipping (real)",
    "Late_delivery_risk",
    "Delivery Status",
    "Shipping Mode",
    "Customer Segment",
    "Market",
    "Order Region",
    "Order Country",
    "Department Name",
    "Category Name",
    "Order Item Quantity",
    "Sales",
    "Order Item Total",
    "Order Profit Per Order",
    "Order Item Discount",
    "Order Item Discount Rate",
    "Order Item Product Price",
    "Type",
]

# Columns that would reconstruct the target. Never use as features.
LEAKAGE_COLS = [
    "Days for shipping (real)",     # actual duration -> label is (real > scheduled)
    "Delivery Status",              # human-readable version of the label
    "Shipping date (DateOrders)",   # post-dispatch timestamp
]

# Customer-identifying fields.
PII_COLS = [
    "Customer Email", "Customer Password", "Customer Fname", "Customer Lname",
    "Customer Street", "Customer Zipcode",
    "Order Customer Id",
]

# ID and free-text columns that carry no modelling signal.
DROP_COLS = [
    "Customer Id", "Order Id", "Order Item Id",
    "Category Id", "Department Id", "Product Card Id", "Product Category Id",
    "Order Item Cardprod Id",
    "Product Description", "Product Image", "Product Name",
    "Benefit per order",             # profit margin, not a delay driver
]

# "Shipping canceled" rows never left the warehouse. They are not
# delay observations and must not enter the training set.
EXCLUDE_DELIVERY_STATUSES = ["Shipping canceled"]

# Features used to train the base model. All are known at order time.
NUMERIC_FEATURES = [
    "Days for shipment (scheduled)",
    "Order Item Quantity",
    "Sales",
    "Order Item Total",
    "Order Profit Per Order",
    "Order Item Discount",
    "Order Item Discount Rate",
    "Order Item Product Price",
    "order_month",
    "order_dow",
    "order_hour",
    "order_quarter",
    "order_is_weekend",
]

CATEGORICAL_FEATURES = [
    "Shipping Mode",
    "Customer Segment",
    "Market",
    "Order Region",
    "Order Country",
    "Department Name",
    "Category Name",
    "Type",
]


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------
def load_and_validate(csv_path: str) -> tuple[pd.DataFrame, dict]:
    """Load DataCo, validate schema, clean, return (df, report)."""
    df = pd.read_csv(csv_path, encoding="latin-1", low_memory=False)
    report: dict = {"rows_raw": int(len(df))}

    # 1. Schema validation
    missing = [c for c in REQUIRED_RAW_COLS if c not in df.columns]
    if missing:
        raise KeyError(
            "DataCo CSV is missing required columns:\n  - "
            + "\n  - ".join(missing)
        )

    # 2. Record distributions BEFORE cleaning so we can compare after
    report["delivery_status_distribution"] = (
        df["Delivery Status"].value_counts().to_dict()
    )

    # 3. Type coercion
    df, coerce_report = _coerce_types(df)
    report.update(coerce_report)

    # 4. Target sanity check on raw values
    if not df["Late_delivery_risk"].dropna().isin([0, 1]).all():
        raise ValueError("Late_delivery_risk contains values other than 0/1")

    # 5. Label integrity check: Late_delivery_risk vs (real - scheduled)
    #    Skipped for canceled rows because their real-duration is meaningless.
    non_canceled = df[~df["Delivery Status"].isin(EXCLUDE_DELIVERY_STATUSES)].copy()
    delay = (
        non_canceled["Days for shipping (real)"]
        - non_canceled["Days for shipment (scheduled)"]
    )
    derived_late = (delay > 0).astype(int)
    agreement = float(
        (derived_late == non_canceled["Late_delivery_risk"]).mean() * 100
    )
    report["label_agreement_pct"] = round(agreement, 2)
    report.setdefault("warnings", [])
    if agreement < 90:
        report["warnings"].append(
            f"Label agreement only {agreement:.2f}%; verify dataset integrity"
        )

    # 6. Drop unrecoverable rows while the status and actual-duration columns
    #    are still available for cancellation and data-integrity checks.
    df, drop_log = _drop_unrecoverable(df)
    report["dropped"] = drop_log

    # 7. Clip + flag outliers (do NOT drop them)
    df, flag_totals = _clip_and_flag(df)
    report["flag_totals"] = flag_totals

    # 8. Drop leakage, PII, IDs and free text before returning cleaned data.
    to_drop = [c for c in LEAKAGE_COLS + PII_COLS + DROP_COLS if c in df.columns]
    df = df.drop(columns=to_drop)
    report["leakage_removed"] = [c for c in LEAKAGE_COLS if c in to_drop]
    report["pii_removed"] = [c for c in PII_COLS if c in to_drop]
    report["id_text_removed"] = [c for c in DROP_COLS if c in to_drop]

    report["rows_final"] = int(len(df))
    report["target_distribution"] = (
        df["Late_delivery_risk"].value_counts().to_dict()
    )
    report["positive_rate"] = round(float(df["Late_delivery_risk"].mean()), 4)

    # 9. Hard gate: the cleaned frame must be usable
    if len(df) == 0:
        raise ValueError("Cleaning removed every row; check input file")
    if not df["Late_delivery_risk"].isin([0, 1]).all():
        raise ValueError("Target not strictly binary after cleaning")
    if df["Late_delivery_risk"].nunique() < 2:
        raise ValueError("Target has only one class after cleaning")

    return df, report


# ---------------------------------------------------------------------------
# Internal steps
# ---------------------------------------------------------------------------
def _coerce_types(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Coerce order date, numeric fields and target to correct dtypes."""
    df = df.copy()
    report: dict = {}

    # Order date: DataCo uses M/D/YYYY H:MM (e.g. "1/1/2015 0:00")
    df["order_date"] = pd.to_datetime(
        df["order date (DateOrders)"],
        format="%m/%d/%Y %H:%M",
        errors="coerce",
    )
    df = df.drop(columns=["order date (DateOrders)"], errors="ignore")

    # Numeric coercion for every feature we plan to use
    numeric_cols = [
        "Days for shipment (scheduled)",
        "Days for shipping (real)",
        "Late_delivery_risk",
        "Order Item Quantity",
        "Sales",
        "Order Item Total",
        "Order Profit Per Order",
        "Order Item Discount",
        "Order Item Discount Rate",
        "Order Item Product Price",
    ]
    for c in numeric_cols:
        df[c] = pd.to_numeric(df[c], errors="coerce")

    # Categorical normalisation: strip whitespace only.
    # Do NOT title-case — the UI must display the values as DataCo stores them.
    for c in CATEGORICAL_FEATURES:
        if c in df.columns:
            df[c] = df[c].astype(str).str.strip().replace({"nan": np.nan})

    report["rows_dropped_bad_date"] = int(df["order_date"].isna().sum())
    return df, report


def _drop_unrecoverable(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Drop rows that cannot produce a valid training example."""
    log: dict = {}

    def _drop(mask, reason):
        n = int(mask.sum())
        if n:
            log[reason] = log.get(reason, 0) + n
        return df[~mask].copy()

    # Null target
    df = _drop(df["Late_delivery_risk"].isna(), "null_target")

    # Invalid target
    df = _drop(~df["Late_delivery_risk"].isin([0, 1]), "invalid_target")

    # Missing order date (already coerced to NaT)
    df = _drop(df["order_date"].isna(), "null_order_date")

    # Canceled shipments — never left the warehouse, not delay observations
    canceled = df["Delivery Status"].isin(EXCLUDE_DELIVERY_STATUSES)
    df = _drop(canceled, "shipping_canceled")

    # Missing scheduled or real duration (needed only for integrity checks;
    # real is dropped later as leakage, but null real breaks the check)
    df = _drop(df["Days for shipment (scheduled)"].isna(), "null_scheduled_days")
    df = _drop(df["Days for shipping (real)"].isna(), "null_real_days")

    # Non-positive sales (returns/refunds) — not representative of forward orders
    df = _drop(df["Sales"] <= 0, "non_positive_sales")

    return df.reset_index(drop=True), log


def _clip_and_flag(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Clip numeric features to plausible ranges and add flag columns.

    Flags are integer columns (0/1) so they survive CSV round-trips.
    """
    df = df.copy()
    flag_totals: dict = {}

    def _flag(mask, name):
        df[name] = mask.astype(int)
        flag_totals[name] = int(mask.sum())

    # Scheduled days should be 0-7 in DataCo. Flag anything outside.
    _flag(~df["Days for shipment (scheduled)"].between(0, 7), "flag_scheduled_outlier")
    df["Days for shipment (scheduled)"] = df["Days for shipment (scheduled)"].clip(0, 7)

    # Real days: plausible range 0-10. Clip, then flag.
    _flag(~df["Days for shipping (real)"].between(0, 10), "flag_real_days_outlier")
    df["Days for shipping (real)"] = df["Days for shipping (real)"].clip(0, 10)

    # Quantity: clip to [1, 1000]
    _flag(~df["Order Item Quantity"].between(1, 1000), "flag_quantity_outlier")
    df["Order Item Quantity"] = df["Order Item Quantity"].clip(1, 1000)

    # Discount rate: clip to [0, 1]
    _flag(~df["Order Item Discount Rate"].between(0, 1), "flag_discount_rate_outlier")
    df["Order Item Discount Rate"] = df["Order Item Discount Rate"].clip(0, 1)

    return df, flag_totals


# ---------------------------------------------------------------------------
# Feature construction
# ---------------------------------------------------------------------------
def build_features(df: pd.DataFrame):
    """Split into (X, y, num_cols, cat_cols).

    Safety net: any leakage column that survived cleaning is dropped here
    again before X is returned, so a future edit to LEAKAGE_COLS cannot
    silently leak into training.
    """
    # Safety net: re-assert leakage is gone
    still_leaking = [c for c in LEAKAGE_COLS if c in df.columns]
    if still_leaking:
        df = df.drop(columns=still_leaking)

    # Extract target
    if "Late_delivery_risk" not in df.columns:
        raise KeyError("Late_delivery_risk missing from dataframe")
    y = df["Late_delivery_risk"].astype(int)
    feat = df.drop(columns=["Late_delivery_risk"])

    # Temporal features (all derivable from order_date, which is pre-dispatch)
    feat["order_month"] = feat["order_date"].dt.month
    feat["order_dow"] = feat["order_date"].dt.day_of_week
    feat["order_hour"] = feat["order_date"].dt.hour
    feat["order_quarter"] = feat["order_date"].dt.quarter
    feat["order_is_weekend"] = (feat["order_dow"] >= 5).astype(int)
    feat = feat.drop(columns=["order_date"])

    num_cols = [c for c in NUMERIC_FEATURES if c in feat.columns]
    cat_cols = [c for c in CATEGORICAL_FEATURES if c in feat.columns]

    missing_num = [c for c in NUMERIC_FEATURES if c not in feat.columns]
    missing_cat = [c for c in CATEGORICAL_FEATURES if c not in feat.columns]
    if missing_num or missing_cat:
        print(f"Warning: missing features: numeric={missing_num} categorical={missing_cat}")

    X = feat[num_cols + cat_cols].copy()
    for c in cat_cols:
        X[c] = X[c].fillna("Unknown").astype(str)

    return X, y, num_cols, cat_cols


# ---------------------------------------------------------------------------
# Diagnostics: helps set context-layer weights without double-counting
# ---------------------------------------------------------------------------
def diagnose_seasonality(df: pd.DataFrame) -> dict:
    """Print how much of the delay signal is already captured by the model's
    own features. Use this to decide context-layer weights.

    If late-rate varies a lot by month, the model already learns a seasonal
    pattern — keep the explicit weather adjustment small.
    If late-rate varies a lot by region, be cautious with regional joins.
    """
    df = df.copy()
    df["order_month"] = df["order_date"].dt.month

    by_month = (
        df.groupby("order_month")["Late_delivery_risk"]
          .mean().round(3).to_dict()
    )
    by_mode = (
        df.groupby("Shipping Mode")["Late_delivery_risk"]
          .mean().round(3).to_dict()
    )
    by_region = (
        df.groupby("Order Region")["Late_delivery_risk"]
          .mean().round(3).to_dict()
    )

    # Compute the spread — high spread = strong existing signal
    month_spread = max(by_month.values()) - min(by_month.values())
    mode_spread = max(by_mode.values()) - min(by_mode.values())
    region_spread = max(by_region.values()) - min(by_region.values())

    print("\nSeasonality diagnostics")
    print(f"  Late rate by month:  {by_month}")
    print(f"  Late rate by mode:   {by_mode}")
    print(f"  Late rate by region: {by_region}")
    print(f"\n  Month spread:  {month_spread:.3f}")
    print(f"  Mode spread:   {mode_spread:.3f}")
    print(f"  Region spread: {region_spread:.3f}")

    if month_spread > 0.15:
        advice = (
            "Model already captures strong seasonality. "
            "Keep weather adjustment weight small (<=0.05)."
        )
    elif month_spread > 0.05:
        advice = (
            "Model captures moderate seasonality. "
            "Use a moderate weather adjustment (0.05-0.10)."
        )
    else:
        advice = (
            "Model captures little seasonality. "
            "A larger weather adjustment (0.10-0.15) is defensible."
        )
    print(f"\n  Advice: {advice}")

    return {
        "by_month": by_month,
        "by_mode": by_mode,
        "by_region": by_region,
        "month_spread": round(month_spread, 3),
        "mode_spread": round(mode_spread, 3),
        "region_spread": round(region_spread, 3),
        "advice": advice,
    }


# ---------------------------------------------------------------------------
# Standalone runner
# ---------------------------------------------------------------------------
def main():
    """Run cleaning, print report, run diagnostics — no training."""
    import sys

    ml_dir = Path(__file__).resolve().parent
    project_dir = ml_dir.parents[2]
    csv_path = Path(sys.argv[1]) if len(sys.argv) > 1 else project_dir / "data" / "DataCoSupplyChainDataset.csv"
    if not csv_path.is_absolute():
        csv_path = Path.cwd() / csv_path
    print(f"Loading: {csv_path}")
    df, report = load_and_validate(csv_path)

    X, y, num_cols, cat_cols = build_features(df)
    engineered = X.copy()
    engineered["Late_delivery_risk"] = y
    data_out = project_dir / "data" / "dataco_feature_engineered.parquet"
    data_out.parent.mkdir(parents=True, exist_ok=True)
    engineered.to_parquet(data_out, index=False)
    report["feature_engineered_path"] = str(data_out)
    report["feature_count"] = int(len(X.columns))
    report["numeric_features"] = num_cols
    report["categorical_features"] = cat_cols

    print("\nCleaning report")
    print(json.dumps(report, indent=2))

    diagnostics = diagnose_seasonality(df)

    out = ml_dir / "reports"
    out.mkdir(exist_ok=True)
    with open(out / "cleaning_report.json", "w") as f:
        json.dump(report, f, indent=2)
    with open(out / "seasonality_diagnostics.json", "w") as f:
        json.dump(diagnostics, f, indent=2)

    print(f"\nReports written to {out.resolve()}")
    print(f"Final row count: {len(df)}")
    print("Columns available for feature building:",
          [c for c in df.columns if c != "Late_delivery_risk"][:10], "...")


if __name__ == "__main__":
    main()
