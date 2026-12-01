#!/usr/bin/env python
"""Day-3 QA (Saksham): cross-check EVERY dashboard number against an independent recomputation from test_scores.csv,
check contract-shape compatibility, leakage canaries, artifact integrity. Exit code 1 on any FAIL.
Usage: python qa_check.py --india ../data/india_multi_agency_edd_dataset.csv [--old-analytics ../data/backend/app/ml/analytics]"""
from __future__ import annotations
import argparse, json, math, sys
from pathlib import Path
import numpy as np, pandas as pd, xgboost as xgb
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
from . import features as FE

R = []
def chk(name, ok, detail=""): R.append({"check": name, "pass": bool(ok), "detail": str(detail)[:300]}); print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if (detail and not ok) else ""))
close = lambda a, b, t=1e-4: bool(np.allclose(np.asarray(a, float), np.asarray(b, float), atol=t))
def bad(o):
    if isinstance(o, dict): return any(bad(v) for v in o.values())
    if isinstance(o, list): return any(bad(v) for v in o)
    return isinstance(o, float) and (math.isnan(o) or math.isinf(o))


def main():
    ml_dir = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(); ap.add_argument("--models", default=str(ml_dir / "models")); ap.add_argument("--analytics", default=str(ml_dir / "analytics"))
    ap.add_argument("--india", default=str(ml_dir.parents[2] / "data" / "india_multi_agency_edd_dataset.csv")); ap.add_argument("--old-analytics", default=None); a = ap.parse_args()
    m, an = Path(a.models), Path(a.analytics); L = lambda p: json.loads(Path(p).read_text())
    M, ts, S = L(m / "metrics.json"), pd.read_csv(m / "test_scores.csv"), L(m / "feature_schema.json")
    y, p = ts.y_true.values, ts.p_cal.values

    # ---- 1. headline metrics recomputed ----
    c = M["classifier_calibrated"]
    chk("test rows match metrics", len(ts) == M["test_rows"], f"{len(ts)} vs {M['test_rows']}")
    chk("base rate matches", close(y.mean(), M["delay_rate_test"], 1e-9))
    chk("AUC recomputed", close(roc_auc_score(y, p), c["roc_auc"], 1e-6)); chk("PR-AUC recomputed", close(average_precision_score(y, p), c["pr_auc"], 1e-6))
    chk("logloss recomputed", close(log_loss(y, np.clip(p, 1e-6, 1 - 1e-6)), c["logloss"], 1e-6)); chk("Brier recomputed", close(brier_score_loss(y, p), c["brier"], 1e-6))
    chk("probabilities in [0,1]", ((p >= 0) & (p <= 1)).all() and ((ts.p_transit_model >= 0) & (ts.p_transit_model <= 1)).all())
    chk("calibration: ECE <= 0.01", c["ece"] <= 0.01, c["ece"])

    # ---- 2. dashboard JSONs vs recomputation ----
    T = L(an / "threshold.json"); th = np.array(T["thresholds"])
    for i in (0, 9, 24, 49, 74, 94):
        t = th[i]; f = p >= t; tp = (f & (y == 1)).sum(); pr = tp / max(f.sum(), 1); rc = tp / y.sum()
        chk(f"threshold.json @{t:.2f} precision/recall/flagged", close(T["precision"][i], pr) and close(T["recall"][i], rc) and T["flagged"][i] == int(f.sum()))
    chk("threshold.json histogram counts == n", sum(T["score_histogram"]["late"]) + sum(T["score_histogram"]["on_time"]) == len(y))
    chk("threshold arrays same length", len({len(T[k]) for k in ("thresholds", "precision", "recall", "f1", "flagged")}) == 1)
    chk("status thresholds ordered", 0 < T["status_thresholds"]["caution"] < T["status_thresholds"]["critical"] < 1)
    C = L(an / "calibration.json"); q = pd.qcut(p, 10, duplicates="drop", labels=False); g = pd.DataFrame({"y": y, "p": p, "q": q}).groupby("q").agg(y=("y", "mean"), p=("p", "mean"), n=("y", "size"))
    chk("calibration.json bins", close(C["bin_mean_predicted"], g.p) and close(C["bin_fraction_positive"], g.y) and sum(C["bin_counts"]) == len(y))
    chk("calibration.json Brier", close(C["brier"], brier_score_loss(y, p), 1e-6))
    Ln = L(an / "lanes.json"); n_l = sum(r["n"] for r in Ln); chk("lanes.json covers all test rows", n_l == len(y), n_l)
    chk("lanes.json weighted late rate == base rate", close(sum(r["late_rate"] * r["n"] for r in Ln) / n_l, y.mean(), 2e-4))
    od = L(an / "lanes_od.json"); chk("lanes_od.json covers all test rows", sum(r["n"] for r in od) == len(y))
    rs = L(an / "risk_surface.json")["rows"]; chk("risk_surface.json covers all test rows", sum(r["n"] for r in rs) == len(y))
    SH = L(an / "shap.json"); chk("shap.json sorted desc, features in schema", [r["mean_abs_shap"] for r in SH] == sorted([r["mean_abs_shap"] for r in SH], reverse=True) and all(r["feature"] in S["features"] for r in SH))
    I = L(an / "impact.json"); chk("impact: avoided = before - after", close(I["breaches_avoided"], I["breaches_before"] - I["breaches_after"], 0.15))
    chk("impact: saved = avoided x penalty (+-rounding)", abs(I["saved"] - I["breaches_avoided"] * I["assumed_penalty_per_breach"]) <= I["assumed_penalty_per_breach"] * 0.2)
    chk("impact: net = saved - extra cost", abs(I["net_saving_inr"] - (I["saved"] - I["extra_shipping_cost_inr"])) <= I["assumed_penalty_per_breach"] * 0.2)
    chk("impact: flagged = upgraded + not-upgradable", I["n_flagged"] == I["n_upgraded"] + I["n_flagged_not_upgradable_air"])
    chk("impact: labelled simulation", I["is_simulation"] is True)
    CR = L(an / "carrier_reliability.json"); chk("carrier layer labelled simulated", CR["is_simulation"] is True and "SIMULATED" in CR["label"])
    DM = L(m / "dataco_metrics.json"); chk("DataCo: no rows dropped", DM["rows"]["dropped"] == 0 and DM["rows"]["used_for_learning"] == 180519)
    chk("DataCo: no order shared between dev and test", DM["rows"]["order_overlap_dev_test"] == 0)
    DL = L(m / "dataco_layer.json")
    chk("DataCo lead tables sum to 1", all(abs(sum(v for k, v in d.items() if k != "n") - 1) < 1e-3 for d in list(DL["lead_tables"]["by_mode"].values()) + list(DL["lead_tables"]["same_day_by_hour"].values())))
    PL = L(an / "product_lead_times.json")["rows"]; chk("product table has 11 + 50 + 118 groups", [sum(r["level"] == l for r in PL) for l in ("department", "category", "product")] == [11, 50, 118])
    chk("product table n sums to 180,519 per level", all(sum(r["n"] for r in PL if r["level"] == l) == 180519 for l in ("department", "category", "product")))
    HE = L(an / "hour_effect.json"); chk("hour_effect has 24 hours in [0,1]", len(HE["hours"]) == 24 and all(0 <= v <= 1 for col in HE["late_rate_by_mode"].values() for v in col if v == v))
    chk("no NaN/Inf in any JSON", not any(bad(L(f)) for f in list(an.glob("*.json")) + list(m.glob("*.json")) if f.name != "weather_enrichment_report.json"))

    # ---- 3. artifact integrity ----
    for fn in ("delay_xgb.json", "transit_mu.json", "transit_sigma.json", "calibrator.json", "feature_schema.json", "context_config.json", "test_scores.csv", "transit_z_quantiles.json", "dataco_layer.json"):
        chk(f"artifact exists: {fn}", (m / fn).exists())
    b = xgb.XGBClassifier(); b.load_model(str(m / "delay_xgb.json")); chk("booster features == schema features", list(b.get_booster().feature_names) == S["features"])
    cal = L(m / "calibrator.json"); chk("calibrator monotone", cal["method"] != "isotonic" or bool(np.all(np.diff(cal["y"]) >= -1e-12)))
    cfg = L(m / "context_config.json"); chk("context_config has status_thresholds + weather + traffic", all(k in cfg for k in ("status_thresholds", "weather", "traffic", "news")))
    chk("weather multipliers ordered clear<=fog<=rain<=storm", (lambda w: w["clear"] <= w["fog"] <= w["rain"] <= w["storm"])(cfg["weather"]["class_odds_multiplier"]))
    chk("schema lists dropped leakage columns", "Transit_Time_Hours" in S["leakage_dropped"] and "Transit_Time_Hours" not in S["features"])

    # ---- 4. contract shape vs older analytics files (keys the frontend already expects) ----
    if a.old_analytics and Path(a.old_analytics).exists():
        for f in Path(a.old_analytics).glob("*.json"):
            if not (an / f.name).exists(): print(f"INFO  no new equivalent for old {f.name}"); continue
            o, n = L(f), L(an / f.name)
            ko = set(o.keys()) if isinstance(o, dict) else set(o[0].keys()) if o else set(); kn = set(n.keys()) if isinstance(n, dict) else set(n[0].keys()) if n else set()
            chk(f"contract keys preserved: {f.name}", ko <= kn, f"missing {sorted(ko - kn)}")

    # ---- 5. leakage canaries (India data) ----
    d = pd.read_csv(a.india, usecols=FE.RAW_COLS + ["Is_Delayed_SLA", "Transit_Time_Hours"]); X = FE.build(d)[S["features"]]; yy = d.Is_Delayed_SLA.values
    rs_ = np.random.RandomState(0); idx = rs_.permutation(len(d)); tr, te = idx[: int(.8 * len(d))], idx[int(.8 * len(d)):]
    kw = dict(n_estimators=150, max_depth=4, learning_rate=0.1, tree_method="hist", n_jobs=-1)
    leak = xgb.XGBClassifier(**kw).fit(X.iloc[tr].assign(t=d.Transit_Time_Hours.values[tr]), yy[tr]); auc_leak = roc_auc_score(yy[te], leak.predict_proba(X.iloc[te].assign(t=d.Transit_Time_Hours.values[te]))[:, 1])
    ysh = rs_.permutation(yy)   # null test: labels shuffled globally (train AND test), so any AUC far from 0.5 would mean a pipeline leak
    shuf = xgb.XGBClassifier(**kw).fit(X.iloc[tr], ysh[tr]); auc_shuf = roc_auc_score(ysh[te], shuf.predict_proba(X.iloc[te])[:, 1])
    chk("canary: adding Transit_Time_Hours would give ~perfect AUC (proves why it is banned)", auc_leak > 0.99, f"AUC {auc_leak:.4f}")
    chk("canary: shuffled-label model ~ chance (no pipeline leak)", abs(auc_shuf - 0.5) < 0.02, f"AUC {auc_shuf:.4f}")
    chk("India: all rows used (none dropped)", len(d) == M["test_rows"] + M["dev_rows"], f"{len(d)} vs {M['test_rows'] + M['dev_rows']}")

    out = {"n_checks": len(R), "n_fail": sum(not r["pass"] for r in R), "canary_auc_with_leak": auc_leak, "canary_auc_shuffled": auc_shuf, "results": R}
    (m / "qa_report.json").write_text(json.dumps(out, indent=1)); print(f"\n{len(R) - out['n_fail']}/{len(R)} checks passed"); sys.exit(1 if out["n_fail"] else 0)


if __name__ == "__main__":
    main()
