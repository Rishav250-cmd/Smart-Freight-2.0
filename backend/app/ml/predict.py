from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import shap
import xgboost as xgb


class DelayPredictor:
    """Load trained DataCo artifacts and score a record using model feature names."""

    def __init__(self, model_dir: str | Path):
        model_dir = Path(model_dir)
        self.model = xgb.XGBClassifier()
        self.model.load_model(str(model_dir / "xgboost_model.json"))
        self.calibrator = joblib.load(model_dir / "calibrator.pkl")
        self.encoder = joblib.load(model_dir / "ordinal_encoder.pkl")
        with (model_dir / "feature_schema.json").open(encoding="utf-8") as file:
            self.schema = json.load(file)
        self.explainer = shap.TreeExplainer(self.model)

    def _prepare(self, record: dict) -> pd.DataFrame:
        values = {}
        for column in self.schema["numeric"]:
            value = pd.to_numeric(
                pd.Series([record.get(column, 0)]), errors="coerce"
            ).fillna(0.0).iloc[0]
            values[column] = float(value)
        for column in self.schema["categorical"]:
            value = record.get(column, "Unknown")
            values[column] = "Unknown" if pd.isna(value) else str(value)

        X = pd.DataFrame([values], columns=self.schema["all"])
        if self.schema["categorical"]:
            X[self.schema["categorical"]] = self.encoder.transform(
                X[self.schema["categorical"]]
            )
        return X

    def predict(self, record: dict) -> dict:
        X = self._prepare(record)
        probability_raw = float(self.model.predict_proba(X)[0, 1])
        probability_calibrated = float(
            self.calibrator.predict(np.array([probability_raw]))[0]
        )

        values = self.explainer.shap_values(X)
        if isinstance(values, list):
            values = values[-1]
        values = np.asarray(values)
        if values.ndim == 3:
            values = values[:, :, -1]
        ranked = sorted(
            zip(self.schema["all"], values[0]),
            key=lambda item: -abs(item[1]),
        )[:5]
        shap_top5 = [
            {"feature": str(feature), "impact": round(float(value), 5)}
            for feature, value in ranked
        ]

        status = (
            "critical" if probability_calibrated >= 0.7
            else "caution" if probability_calibrated >= 0.4
            else "stable"
        )
        return {
            "delay_probability_raw": round(probability_raw, 4),
            "delay_probability_calibrated": round(probability_calibrated, 4),
            "status": status,
            "shap_top5": shap_top5,
        }
