from __future__ import annotations

import json
from pathlib import Path

import yaml

from .analytics import run_analytics
from .data_cleaning import build_features, load_and_validate
from .train_model import train_model

PROJECT_DIR = Path(__file__).resolve().parent


def _load_config():
    with (PROJECT_DIR / "config.yaml").open(encoding="utf-8") as file:
        cfg = yaml.safe_load(file)
    for key, value in cfg["paths"].items():
        path = Path(value)
        cfg["paths"][key] = str(path if path.is_absolute() else PROJECT_DIR / path)
    return cfg


def main():
    cfg = _load_config()

    print("[1/4] Loading and validating DataCo")
    df, data_report = load_and_validate(cfg["paths"]["raw_csv"])

    print("[2/4] Building pre-dispatch features")
    X, y, numeric, categorical = build_features(df)

    print("[3/4] Training XGBoost and fitting independent calibration")
    (
        model_metrics,
        model,
        calibrator,
        encoder,
        X_test_raw,
        X_test_encoded,
        y_test,
        probability_raw,
        probability_calibrated,
    ) = train_model(X, y, numeric, categorical, cfg)

    print("[4/4] Writing contract-shaped analytics")
    analytics_status = run_analytics(
        cfg,
        model,
        calibrator,
        encoder,
        X_test_raw,
        X_test_encoded,
        y_test,
        probability_calibrated,
        categorical,
    )

    report = {
        "data": data_report,
        "model": model_metrics,
        "analytics": analytics_status,
        "scope_note": (
            "DataCo is a global historical dataset. Weather and traffic context "
            "are not model features; apply live route context separately."
        ),
        "split": {
            "train": 0.60,
            "early_stopping_validation": 0.10,
            "calibration": 0.10,
            "test": 0.20,
            "random_state": int(cfg["model"]["random_state"]),
        },
    }
    report_dir = Path(cfg["paths"]["report_dir"])
    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / "pipeline_report.json"
    with report_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=2)

    print(json.dumps(report, indent=2))
    print(f"Pipeline complete. Report: {report_path}")


if __name__ == "__main__":
    main()
