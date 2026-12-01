#!/usr/bin/env python
"""Freeze the final model (Day 3): sha256 of every artifact + data file, library versions, seeds, QA status -> models/MODEL_FREEZE.json.
Any later change to a hash means the model was retrained after the freeze: re-run QA and regenerate analytics + RESULTS.md."""
import hashlib, json, platform, sys, time
from pathlib import Path
import numpy as np, pandas as pd, sklearn, xgboost, shap, optuna

def sha(p): h = hashlib.sha256(); h.update(Path(p).read_bytes()); return h.hexdigest()
ml_dir = Path(__file__).resolve().parent
m, an = ml_dir / "models", ml_dir / "analytics"
data = Path(sys.argv[1] if len(sys.argv) > 1 else ml_dir.parents[2] / "data")
QA = json.loads((m / "qa_report.json").read_text()); M = json.loads((m / "metrics.json").read_text())
assert QA["n_fail"] == 0, "QA must pass before freezing"
out = {"frozen_at": time.strftime("%Y-%m-%d %H:%M:%S"), "qa": f"{QA['n_checks'] - QA['n_fail']}/{QA['n_checks']} checks pass", "seed": 42,
       "versions": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__, "scikit-learn": sklearn.__version__, "xgboost": xgboost.__version__, "shap": shap.__version__, "optuna": optuna.__version__},
       "headline": {k: M["classifier_calibrated"][k] for k in ("roc_auc", "pr_auc", "logloss", "brier", "ece")}, "features": M["features"],
       "models": {f.name: sha(f) for f in sorted(m.glob("*")) if f.is_file() and f.name not in ("MODEL_FREEZE.json", "weather_cache.parquet")},
       "analytics": {f.name: sha(f) for f in sorted(an.glob("*.json"))},
       "data": {f.name: sha(f) for f in sorted(data.glob("*.csv")) if f.name in ("india_multi_agency_edd_dataset.csv", "DataCoSupplyChainDataset.csv", "Delivery_Logistics.csv", "zomato_delivery_operations.csv")}}
(m / "MODEL_FREEZE.json").write_text(json.dumps(out, indent=1)); print(json.dumps({k: out[k] for k in ("frozen_at", "qa", "versions", "headline")}, indent=1)); print(len(out["models"]), "model files,", len(out["analytics"]), "analytics files,", len(out["data"]), "data files hashed")
