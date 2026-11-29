from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import shap
from sklearn.metrics import brier_score_loss, precision_recall_fscore_support


def _threshold_sweep(y_true, probability, cfg):
    settings = cfg["analytics"]
    thresholds = np.arange(
        settings["threshold_start"],
        settings["threshold_end"] + 1e-9,
        settings["threshold_step"],
    )
    precision, recall, f1, flagged = [], [], [], []
    for threshold in thresholds:
        predicted = (probability >= threshold).astype("int8")
        p, r, f, _ = precision_recall_fscore_support(
            y_true, predicted, average="binary", zero_division=0
        )
        precision.append(round(float(p), 4))
        recall.append(round(float(r), 4))
        f1.append(round(float(f), 4))
        flagged.append(int(predicted.sum()))

    edges = np.linspace(0.0, 1.0, int(settings["histogram_bins"]) + 1)
    positive = np.histogram(probability[y_true == 1], bins=edges)[0]
    on_time = np.histogram(probability[y_true == 0], bins=edges)[0]
    return {
        "thresholds": [round(float(value), 2) for value in thresholds],
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "flagged": flagged,
        "score_histogram": {
            "bins": [round(float((left + right) / 2), 3)
                     for left, right in zip(edges[:-1], edges[1:])],
            "late": [int(value) for value in positive],
            "on_time": [int(value) for value in on_time],
        },
    }


def _calibration(y_true, probability):
    edges = np.linspace(0.0, 1.0, 11)
    bin_ids = np.digitize(probability, edges[1:-1], right=False)
    predicted_means, observed_rates = [], []
    for bin_id in range(len(edges) - 1):
        mask = bin_ids == bin_id
        if mask.any():
            predicted_means.append(round(float(probability[mask].mean()), 4))
            observed_rates.append(round(float(y_true[mask].mean()), 4))
    return {
        "bin_mean_predicted": predicted_means,
        "bin_fraction_positive": observed_rates,
        "brier": round(float(brier_score_loss(y_true, probability)), 4),
    }


def _lanes(X_test_raw, y_test, probability):
    frame = X_test_raw[["Order Region", "Shipping Mode"]].copy()
    frame["late"] = y_test.to_numpy()
    frame["predicted_risk"] = probability
    rows = (
        frame.groupby(["Order Region", "Shipping Mode"], dropna=False)
        .agg(
            late_rate=("late", "mean"),
            avg_predicted_risk=("predicted_risk", "mean"),
            n=("late", "size"),
        )
        .reset_index()
    )
    rows["late_rate"] = rows["late_rate"].round(4)
    rows["avg_predicted_risk"] = rows["avg_predicted_risk"].round(4)
    return [
        {
            "region": str(row["Order Region"]),
            "shipping_mode": str(row["Shipping Mode"]),
            "late_rate": float(row["late_rate"]),
            "avg_predicted_risk": float(row["avg_predicted_risk"]),
            "n": int(row["n"]),
        }
        for _, row in rows.iterrows()
    ]


def _global_shap(model, X_test_encoded, cfg):
    sample_size = min(int(cfg["analytics"]["shap_sample_size"]), len(X_test_encoded))
    sample = X_test_encoded.sample(sample_size, random_state=42)
    values = shap.TreeExplainer(model).shap_values(sample)
    if isinstance(values, list):
        values = values[-1]
    values = np.asarray(values)
    if values.ndim == 3:
        values = values[:, :, -1]
    importance = np.abs(values).mean(axis=0)
    ranked = sorted(
        zip(X_test_encoded.columns, importance), key=lambda item: -item[1]
    )[:15]
    return [
        {"feature": str(feature), "mean_abs_shap": round(float(value), 5)}
        for feature, value in ranked
    ]


def _business_impact(
    model, calibrator, encoder, X_test_raw, categorical, cfg
):
    settings = cfg["analytics"]
    threshold = 0.5
    baseline_encoded = X_test_raw.copy()
    upgraded = X_test_raw.copy()
    mode_column = "Shipping Mode"
    if mode_column in upgraded.columns:
        upgraded[mode_column] = settings["upgrade_mode_to"]

    if categorical:
        baseline_encoded[categorical] = encoder.transform(
            baseline_encoded[categorical]
        )
        upgraded[categorical] = encoder.transform(upgraded[categorical])

    baseline_prob = calibrator.predict(model.predict_proba(baseline_encoded)[:, 1])
    upgraded_prob = calibrator.predict(model.predict_proba(upgraded)[:, 1])
    before = int((baseline_prob >= threshold).sum())
    after = int((upgraded_prob >= threshold).sum())
    avoided = before - after
    penalty = float(settings["penalty_per_breach_inr"])
    return {
        "assumed_penalty_per_breach": penalty,
        "breaches_before": before,
        "breaches_after": after,
        "saved": round(avoided * penalty, 2),
        "is_simulation": True,
    }


def run_analytics(
    cfg,
    model,
    calibrator,
    encoder,
    X_test_raw,
    X_test_encoded,
    y_test,
    probability_calibrated,
    categorical,
):
    out_dir = Path(cfg["paths"]["analytics_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    y_array = y_test.to_numpy()
    results = {
        "threshold": _threshold_sweep(y_array, probability_calibrated, cfg),
        "calibration": _calibration(y_array, probability_calibrated),
        "lanes": _lanes(X_test_raw, y_test, probability_calibrated),
        "shap": _global_shap(model, X_test_encoded, cfg),
        "impact": _business_impact(
            model, calibrator, encoder, X_test_raw, categorical, cfg
        ),
    }
    for name, payload in results.items():
        with (out_dir / f"{name}.json").open("w", encoding="utf-8") as file:
            json.dump(payload, file, indent=2)
    return {name: (len(value) if isinstance(value, list) else "ok")
            for name, value in results.items()}
