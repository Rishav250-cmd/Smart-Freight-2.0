"""Analytics JSONs for Vaibhavi's graphs (shapes match the existing /contracts files). All from the untouched test set."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np, pandas as pd
from . import features as FE
from .predict import Engine

CITY_LATLON = {"Ahmedabad": (23.02, 72.57), "Bengaluru": (12.97, 77.59), "Chennai": (13.08, 80.27), "Delhi_NCR": (28.61, 77.21),
               "Guwahati": (26.14, 91.74), "Hyderabad": (17.39, 78.49), "Kolkata": (22.57, 88.36), "Mumbai": (19.08, 72.88),
               "Pune": (18.52, 73.86), "Srinagar": (34.08, 74.80)}
PENALTY_INR = 1500.0  # PARAMETER (assumption): contractual/goodwill cost per SLA breach; UI slider sweeps it


def r(x, n=4): return np.round(np.asarray(x, float), n).tolist()


def build_all(model_dir: Path, out: Path, raw_cols_path: Path, full_raw=None):
    out.mkdir(parents=True, exist_ok=True); model_dir = Path(model_dir)
    ts = pd.read_csv(raw_cols_path); eng = Engine(model_dir); y, p = ts.y_true.values, ts.p_cal.values
    W = lambda n, o: (out / n).write_text(json.dumps(o))

    # 1. threshold slider arrays (client computes P/R/F1/flagged per drag)
    th = np.round(np.arange(0.01, 0.96, 0.01), 2); P, R, F, N = [], [], [], []
    for t in th:
        f = p >= t; tp = (f & (y == 1)).sum(); pr = tp / max(f.sum(), 1); rc = tp / y.sum()
        P.append(pr); R.append(rc); F.append(2 * pr * rc / (pr + rc + 1e-12)); N.append(int(f.sum()))
    bins = np.linspace(0, 1, 11); W("threshold.json", {"thresholds": r(th, 2), "precision": r(P), "recall": r(R), "f1": r(F), "flagged": N,
        "score_histogram": {"bins": r((bins[:-1] + bins[1:]) / 2, 2), "late": np.histogram(p[y == 1], bins)[0].tolist(), "on_time": np.histogram(p[y == 0], bins)[0].tolist()},
        })

    # 2. calibration (quantile bins: positives are rare, uniform bins would be empty)
    q = pd.qcut(p, 10, duplicates="drop", labels=False); g = pd.DataFrame({"y": y, "p": p, "q": q}).groupby("q").agg(y=("y", "mean"), p=("p", "mean"), n=("y", "size"))
    W("calibration.json", {"bin_mean_predicted": r(g.p), "bin_fraction_positive": r(g.y),
                           "brier": float(np.mean((p - y) ** 2))})

    # 3. global SHAP top 15
    X = FE.build(ts)[eng.feats]; s = X.sample(min(5000, len(X)), random_state=0)
    sv = np.abs(np.asarray(eng.expl.shap_values(s))).mean(0)
    W("shap.json", [{"feature": f, "mean_abs_shap": round(float(v), 5)} for f, v in sorted(zip(eng.feats, sv), key=lambda t: -t[1])[:15]])

    # 4. lanes heatmap (contract shape: region x shipping mode) + OD lanes with coordinates for the map
    ts["risk"] = p
    lanes = ts.groupby(["Destination_City", "Shipment_Mode"]).agg(late_rate=("y_true", "mean"), avg_predicted_risk=("risk", "mean"), n=("y_true", "size")).reset_index()
    W("lanes.json", [{"region": a, "shipping_mode": b, "late_rate": round(c, 4), "avg_predicted_risk": round(d, 4), "n": int(n)} for a, b, c, d, n in lanes.itertuples(index=False)])
    od = ts.groupby(["Origin_City", "Destination_City"]).agg(late_rate=("y_true", "mean"), avg_predicted_risk=("risk", "mean"), n=("y_true", "size")).reset_index()
    W("lanes_od.json", [{"origin": a, "destination": b, "origin_latlon": CITY_LATLON[a], "dest_latlon": CITY_LATLON[b], "late_rate": round(c, 4),
                         "avg_predicted_risk": round(d, 4), "n": int(n)} for a, b, c, d, n in od.itertuples(index=False)])
    ts["band"] = pd.cut(ts.Distance_km, [0, 500, 1000, 1500, 2000, 2500], labels=["<500", "500-1000", "1000-1500", "1500-2000", "2000+"])
    ts["season"] = np.where(ts.Festival_Peak.notna(), "festival", "regular")
    rs = ts.groupby(["band", "season", "Shipment_Mode"], observed=True).agg(late_rate=("y_true", "mean"), avg_predicted_risk=("risk", "mean"), n=("y_true", "size")).reset_index()
    W("risk_surface.json", {"note": "Where risk actually varies in this data: distance band x season x mode. City/zone lanes are ~flat (see lanes.json).",
                            "rows": [{"distance_km": str(a), "season": b, "shipping_mode": c, "late_rate": round(d, 4), "avg_predicted_risk": round(e, 4), "n": int(n)} for a, b, c, d, e, n in rs.itertuples(index=False)]})

    # 5. business impact SIMULATION: upgrade flagged Surface -> Air, deadline stays the promised one (144h)
    flag = (p >= eng.thr["critical"]); up = flag & (ts.Shipment_Mode.values == "Surface")
    Xu = X[up].copy(); Xu["is_air"] = 1.0
    after = eng.p_late(Xu, ts.deadline_hours.values[up]); before_exp = p[up]
    cm = lambda m: np.array([eng.cost_estimate(m, d, w) for d, w in zip(ts.Distance_km[up], ts.Weight_kg[up])])
    extra = float((cm("Air") - cm("Surface")).sum()); saved_n = float(before_exp.sum() - after.sum())
    sweep = [{"penalty_per_breach_inr": pen, "penalty_saved_inr": round(saved_n * pen), "net_saving_inr": round(saved_n * pen - extra)} for pen in (500, 1000, 1500, 2500, 5000, 10000)]
    air = flag & ~up; Xa = X[air]; da = ts.deadline_hours.values[air]
    ext = float(p[air].sum() - eng.p_late(Xa, da + 24).sum()) if air.any() else 0.0   # lever 2: promise +24h on flagged Air
    impact_detail = {"lever_extend_deadline_24h_for_air": {"n": int(air.sum()), "breaches_avoided": round(ext, 1), "saved_inr_at_assumed_penalty": round(ext * PENALTY_INR),
        "note": "cost = customer-promise change only; no freight cost"},"is_simulation": True, "assumed_penalty_per_breach": PENALTY_INR, "flag_threshold": eng.thr["critical"],
        "n_test": int(len(y)), "n_flagged": int(flag.sum()), "n_upgraded": int(up.sum()), "n_flagged_not_upgradable_air": int((flag & ~up).sum()),
        "breaches_before": round(float(before_exp.sum()), 1), "breaches_before_actual": int(y[up].sum()), "breaches_after": round(float(after.sum()), 1),
        "breaches_avoided": round(saved_n, 1), "saved": round(saved_n * PENALTY_INR), "extra_shipping_cost_inr": round(extra),
        "net_saving_inr": round(saved_n * PENALTY_INR - extra), "penalty_sweep": sweep,
        "method": "Re-scored with transit-time model: mode=Air, deadline fixed to the promised Surface SLA (mode upgrade does not shorten the customer's deadline). Extra cost from per-mode linear cost model fitted on data."}
    W("impact_detail.json", impact_detail)
    W("impact.json", {"assumed_penalty_per_breach": PENALTY_INR,
        "breaches_before": int(round(before_exp.sum())), "breaches_after": int(round(after.sum())),
        "saved": round(saved_n * PENALTY_INR), "is_simulation": True})
    print("analytics written:", sorted(f.name for f in out.glob("*.json")))


if __name__ == "__main__":
    import sys
    ml_dir = Path(__file__).resolve().parent
    m = Path(sys.argv[1]) if len(sys.argv) > 1 else ml_dir / "models"
    o = Path(sys.argv[2]) if len(sys.argv) > 2 else ml_dir / "analytics"
    build_all(m, o, m / "test_scores.csv")
