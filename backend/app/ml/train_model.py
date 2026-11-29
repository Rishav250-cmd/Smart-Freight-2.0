from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OrdinalEncoder


def _encode_part(frame, encoder, categorical):
    encoded = frame.copy()
    if categorical:
        encoded[categorical] = encoder.transform(frame[categorical])
    return encoded


def train_model(X, y, numeric, categorical, cfg):
    model_cfg = cfg["model"]
    model_dir = Path(cfg["paths"]["model_dir"])
    model_dir.mkdir(parents=True, exist_ok=True)
    seed = int(model_cfg["random_state"])

    X_trainvalcal, X_test, y_trainvalcal, y_test = train_test_split(
        X,
        y,
        test_size=float(model_cfg["test_size"]),
        random_state=seed,
        stratify=y,
    )
    X_trainval, X_cal, y_trainval, y_cal = train_test_split(
        X_trainvalcal,
        y_trainvalcal,
        test_size=float(model_cfg["calibration_size"]),
        random_state=seed,
        stratify=y_trainvalcal,
    )
    X_train, X_val, y_train, y_val = train_test_split(
        X_trainval,
        y_trainval,
        test_size=float(model_cfg["validation_size"]),
        random_state=seed,
        stratify=y_trainval,
    )

    encoder = OrdinalEncoder(
        handle_unknown="use_encoded_value",
        unknown_value=-1,
    )
    X_train_enc = X_train.copy()
    if categorical:
        X_train_enc[categorical] = encoder.fit_transform(X_train[categorical])
    X_val_enc = _encode_part(X_val, encoder, categorical)
    X_cal_enc = _encode_part(X_cal, encoder, categorical)
    X_test_enc = _encode_part(X_test, encoder, categorical)

    model = xgb.XGBClassifier(
        n_estimators=int(model_cfg["n_estimators"]),
        max_depth=int(model_cfg["max_depth"]),
        learning_rate=float(model_cfg["learning_rate"]),
        subsample=float(model_cfg["subsample"]),
        colsample_bytree=float(model_cfg["colsample_bytree"]),
        eval_metric="auc",
        early_stopping_rounds=int(model_cfg["early_stopping_rounds"]),
        random_state=seed,
        n_jobs=-1,
    )
    model.fit(
        X_train_enc,
        y_train,
        eval_set=[(X_val_enc, y_val)],
        verbose=False,
    )

    # Calibrate on its own split; the final test set remains untouched until scoring.
    p_calibration_raw = model.predict_proba(X_cal_enc)[:, 1]
    calibrator = IsotonicRegression(out_of_bounds="clip")
    calibrator.fit(p_calibration_raw, y_cal.to_numpy())

    p_test_raw = model.predict_proba(X_test_enc)[:, 1]
    p_test_cal = calibrator.predict(p_test_raw)
    y_test_array = y_test.to_numpy()
    y_pred = (p_test_cal >= 0.5).astype("int8")

    metrics = {
        "auc_raw": float(roc_auc_score(y_test_array, p_test_raw)),
        "auc_calibrated": float(roc_auc_score(y_test_array, p_test_cal)),
        "accuracy": float(accuracy_score(y_test_array, y_pred)),
        "precision": float(precision_score(y_test_array, y_pred, zero_division=0)),
        "recall": float(recall_score(y_test_array, y_pred, zero_division=0)),
        "f1": float(f1_score(y_test_array, y_pred, zero_division=0)),
        "brier_raw": float(brier_score_loss(y_test_array, p_test_raw)),
        "brier_calibrated": float(brier_score_loss(y_test_array, p_test_cal)),
        "train_rows": int(len(y_train)),
        "validation_rows": int(len(y_val)),
        "calibration_rows": int(len(y_cal)),
        "test_rows": int(len(y_test)),
        "positive_rate_test": float(y_test.mean()),
        "best_iteration": int(model.best_iteration),
    }

    model.save_model(str(model_dir / "xgboost_model.json"))
    joblib.dump(calibrator, model_dir / "calibrator.pkl")
    joblib.dump(encoder, model_dir / "ordinal_encoder.pkl")
    with (model_dir / "feature_schema.json").open("w", encoding="utf-8") as file:
        json.dump(
            {"numeric": numeric, "categorical": categorical, "all": list(X.columns)},
            file,
            indent=2,
        )

    return metrics, model, calibrator, encoder, X_test, X_test_enc, y_test, p_test_raw, p_test_cal
