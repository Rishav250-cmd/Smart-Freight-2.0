#!/usr/bin/env python
"""SmartFreight model training (Saksham). Usage: python train.py --data ../data/india_multi_agency_edd_dataset.csv
Pipeline: validate label -> leakage-safe features -> forward feature selection (CV) -> Optuna (CV, monotone XGB)
-> 5-fold OOF (cross-fitted calibrator + residual CDF, no wasted holdout) -> final fit -> untouched test eval
-> artifacts in models/ + analytics JSONs."""
from __future__ import annotations
import argparse, json, os, time, warnings
from pathlib import Path
import numpy as np, pandas as pd, xgboost as xgb, optuna
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold, train_test_split
from . import features as FE
from . import build_context_config as BCC

ML_DIR = Path(__file__).resolve().parent
REPO_DIR = ML_DIR.parents[2]

warnings.filterwarnings("ignore"); optuna.logging.set_verbosity(optuna.logging.WARNING)
CORE_TARGETS = ["Is_Delayed_SLA", "Transit_Time_Hours"]


def log(*a): print(f"[{time.strftime('%H:%M:%S')}]", *a, flush=True)
def clipp(p): return np.clip(p, 1e-6, 1 - 1e-6)
def logit(p): p = clipp(p); return np.log(p / (1 - p))
def sig(x): return 1 / (1 + np.exp(-x))


def ece(y, p, bins=10):
    q = pd.qcut(p, bins, duplicates="drop", labels=False)
    g = pd.DataFrame({"y": y, "p": p, "q": q}).groupby("q").agg(y=("y", "mean"), p=("p", "mean"), n=("y", "size"))
    return float((g.n * (g.y - g.p).abs()).sum() / g.n.sum())


def metrics(y, p):
    return {"roc_auc": float(roc_auc_score(y, p)), "pr_auc": float(average_precision_score(y, p)),
            "logloss": float(log_loss(y, clipp(p))), "brier": float(brier_score_loss(y, p)), "ece": ece(y, p)}


def clf(params, feats, a, n_est=1500, es=40):
    mono = tuple(FE.MONOTONE.get(f, 0) for f in feats)
    return xgb.XGBClassifier(objective="binary:logistic", tree_method="hist", eval_metric="logloss", n_estimators=n_est,
                             monotone_constraints=mono, n_jobs=a.jobs, random_state=a.seed, early_stopping_rounds=es, **params)


def cv_loss(X, y, feats, params, a, k=3, n_est=1500):
    losses, iters = [], []
    for tr, va in StratifiedKFold(k, shuffle=True, random_state=a.seed).split(X, y):
        m = clf(params, feats, a, n_est).fit(X.iloc[tr][feats], y[tr], eval_set=[(X.iloc[va][feats], y[va])], verbose=False)
        losses.append(m.best_score); iters.append(m.best_iteration + 1)
    return np.array(losses), int(np.mean(iters))


def select_features(X, y, a):
    fast = dict(learning_rate=0.15, max_depth=4, subsample=0.9)
    chosen, best, trail = [], np.inf, []
    remaining = list(FE.CANDIDATES)
    while remaining:
        ok = [f for f in remaining if f != "festival_type" or "is_festival" in chosen]  # refinement only after the binary flag
        scores = {f: cv_loss(X, y, chosen + [f], fast, a, n_est=400) for f in ok}
        f, (fl, _) = min(scores.items(), key=lambda kv: kv[1][0].mean())
        gain = (best - fl.mean()) if chosen else np.inf
        base_folds = trail[-1]["fold_losses"] if trail else None
        wins = int((np.array(base_folds) - fl > 0).sum()) if base_folds else 3
        trail.append({"tried": {k: round(float(v[0].mean()), 5) for k, v in scores.items()}, "best": f,
                      "logloss": round(float(fl.mean()), 5), "gain": None if chosen == [] else round(float(gain), 5),
                      "fold_losses": fl.tolist()})
        if chosen and (gain < a.min_gain or wins < 2):
            trail[-1]["stopped"] = True; break
        chosen.append(f); remaining.remove(f); best = fl.mean()
        log(f"  select +{f}: cv logloss {best:.5f}")
    return chosen, trail


def tune(X, y, feats, a):
    def obj(t):
        p = dict(learning_rate=0.08, max_depth=t.suggest_int("max_depth", 2, 6),
                 min_child_weight=t.suggest_float("min_child_weight", 1, 100, log=True),
                 subsample=t.suggest_float("subsample", 0.6, 1.0), colsample_bytree=t.suggest_float("colsample_bytree", 0.6, 1.0),
                 reg_lambda=t.suggest_float("reg_lambda", 1e-2, 30, log=True), gamma=t.suggest_float("gamma", 0, 2),
                 max_bin=t.suggest_int("max_bin", 32, 256, log=True))
        l, _ = cv_loss(X, y, feats, p, a); return float(l.mean())
    st = optuna.create_study(direction="minimize", sampler=optuna.samplers.TPESampler(seed=a.seed))
    st.enqueue_trial(dict(max_depth=4, min_child_weight=5, subsample=0.9, colsample_bytree=1.0, reg_lambda=1.0, gamma=0.0, max_bin=256))
    st.optimize(obj, n_trials=a.trials, timeout=a.timeout)
    bp = dict(st.best_params); bp["learning_rate"] = 0.03
    return bp, st.best_value


def fit_calibrators(p_oof, y, seed):
    """Choose none / platt / isotonic by 5-fold CV logloss on OOF scores; switch from 'none' only if >1% better."""
    res = {k: np.zeros(len(y)) for k in ("none", "platt", "isotonic")}
    for tr, va in StratifiedKFold(5, shuffle=True, random_state=seed).split(p_oof, y):
        res["none"][va] = p_oof[va]
        lr = LogisticRegression(C=1e6).fit(logit(p_oof[tr]).reshape(-1, 1), y[tr])
        res["platt"][va] = lr.predict_proba(logit(p_oof[va]).reshape(-1, 1))[:, 1]
        res["isotonic"][va] = IsotonicRegression(out_of_bounds="clip", y_min=1e-5, y_max=1 - 1e-5).fit(p_oof[tr], y[tr]).predict(p_oof[va])
    ll = {k: float(log_loss(y, clipp(v))) for k, v in res.items()}
    pick = min(ll, key=ll.get)
    if pick != "none" and ll[pick] > ll["none"] * 0.99: pick = "none"
    if pick == "platt":
        lr = LogisticRegression(C=1e6).fit(logit(p_oof).reshape(-1, 1), y)
        cal = {"method": "platt", "a": float(lr.coef_[0, 0]), "b": float(lr.intercept_[0])}
    elif pick == "isotonic":
        iso = IsotonicRegression(out_of_bounds="clip", y_min=1e-5, y_max=1 - 1e-5).fit(p_oof, y)
        cal = {"method": "isotonic", "x": iso.X_thresholds_.tolist(), "y": iso.y_thresholds_.tolist()}
    else: cal = {"method": "none"}
    return cal, ll


def apply_cal(cal, p):
    if cal["method"] == "platt": return sig(cal["a"] * logit(p) + cal["b"])
    if cal["method"] == "isotonic": return np.interp(p, cal["x"], cal["y"])
    return np.asarray(p)


def reg(depth, feats, a, mono):
    return xgb.XGBRegressor(n_estimators=3000, learning_rate=0.05, max_depth=depth, tree_method="hist", n_jobs=a.jobs,
                            random_state=a.seed, early_stopping_rounds=50, monotone_constraints=mono)


def fit_dist(Xtr, Ttr, Xva, Tva, feats, a):
    """Transit-hours model: T = mu(x) + sigma(x)*z. Noise is additive & heteroscedastic (festival -> wider)."""
    mono = tuple(FE.MONOTONE_TIME.get(f, 0) for f in feats)
    mu = reg(4, feats, a, mono).fit(Xtr[feats], Ttr, eval_set=[(Xva[feats], Tva)], verbose=False)
    rtr, rva = Ttr - mu.predict(Xtr[feats]), Tva - mu.predict(Xva[feats])
    sg = reg(3, feats, a, None).fit(Xtr[feats], np.abs(rtr), eval_set=[(Xva[feats], np.abs(rva))], verbose=False)
    return mu, sg


def sigma(sg, X): return np.maximum(sg.predict(X), 0.5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(REPO_DIR / "data" / "india_multi_agency_edd_dataset.csv"))
    ap.add_argument("--aux", default=None, help="dir with Delivery_Logistics.csv + zomato csv (default: dir of --data)")
    ap.add_argument("--out", default=str(ML_DIR / "models")); ap.add_argument("--analytics", default=str(ML_DIR / "analytics"))
    ap.add_argument("--trials", type=int, default=30); ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--min-gain", type=float, default=3e-4, help="min CV logloss gain to keep a feature")
    ap.add_argument("--skip-select", action="store_true", help="use is_air, Distance_km, is_festival")
    ap.add_argument("--no-analytics", action="store_true")
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 1); ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args(); t0 = time.time()
    out, data = Path(a.out), Path(a.data); out.mkdir(parents=True, exist_ok=True)

    # ---- 1. load + validate (label must equal 'transit > mode deadline') ----
    raw = pd.read_csv(data, usecols=FE.RAW_COLS + CORE_TARGETS)
    X, y = FE.build(raw), raw.Is_Delayed_SLA.values.astype(int)
    T, D = raw.Transit_Time_Hours.values.astype("float64"), FE.sla_hours(raw.Shipment_Mode)
    agree = float(((T > D).astype(int) == y).mean())
    log(f"rows={len(raw)} delay_rate={y.mean():.4f} label==(transit>deadline): {agree:.5f}")
    assert agree > 0.999, "label rule changed - revisit deadline logic"

    # ---- 2. untouched test split ----
    idx_dev, idx_te = train_test_split(np.arange(len(raw)), test_size=0.2, stratify=y, random_state=a.seed)
    Xd, yd, Td, Dd = X.iloc[idx_dev].reset_index(drop=True), y[idx_dev], T[idx_dev], D[idx_dev]
    Xt, yt, Tt, Dt, rawt = X.iloc[idx_te].reset_index(drop=True), y[idx_te], T[idx_te], D[idx_te], raw.iloc[idx_te].reset_index(drop=True)

    # ---- 3. feature selection ----
    if a.skip_select:
        feats, trail = ["is_air", "Distance_km", "is_festival"], []
    else:
        log("forward feature selection (CV logloss)"); feats, trail = select_features(Xd, yd, a)
    log("features:", feats)

    # ---- 4. tune ----
    log(f"optuna {a.trials} trials / {a.timeout}s"); params, cvbest = tune(Xd, yd, feats, a); log("best", params, f"cv={cvbest:.5f}")

    # ---- 5. 5-fold OOF: classifier scores + standardised residuals for the transit model ----
    oof, z_all, iters, titer = np.zeros(len(yd)), [], [], []
    for k, (tr, va) in enumerate(StratifiedKFold(5, shuffle=True, random_state=a.seed).split(Xd, yd)):
        m = clf(params, feats, a, 4000, 100).fit(Xd.iloc[tr][feats], yd[tr], eval_set=[(Xd.iloc[va][feats], yd[va])], verbose=False)
        oof[va] = m.predict_proba(Xd.iloc[va][feats])[:, 1]; iters.append(m.best_iteration + 1)
        mu, sg = fit_dist(Xd.iloc[tr], Td[tr], Xd.iloc[va], Td[va], feats, a)
        z_all.append((Td[va] - mu.predict(Xd.iloc[va][feats])) / sigma(sg, Xd.iloc[va][feats])); titer.append(mu.best_iteration + 1)
    cal, cal_ll = fit_calibrators(oof, yd, a.seed); log("calibration pick:", cal["method"], cal_ll)
    pcal_oof = apply_cal(cal, oof)
    z = np.concatenate(z_all); zq = np.quantile(z, np.linspace(0, 1, 4001))

    # ---- 6. final fit on all dev data ----
    final = clf({**params}, feats, a, int(np.mean(iters) * 1.1), None).set_params(early_stopping_rounds=None)
    final.fit(Xd[feats], yd, verbose=False)
    nd = len(Xd); cut = int(nd * 0.9); perm = np.random.RandomState(a.seed).permutation(nd)  # 10% only for early-stop of dist models
    mu, sg = fit_dist(Xd.iloc[perm[:cut]], Td[perm[:cut]], Xd.iloc[perm[cut:]], Td[perm[cut:]], feats, a)

    # ---- 7. test evaluation ----
    p_raw = final.predict_proba(Xt[feats])[:, 1]; p_cal = apply_cal(cal, p_raw)
    p_dist = 1 - np.interp((Dt - mu.predict(Xt[feats])) / sigma(sg, Xt[feats]), zq, np.linspace(0, 1, len(zq)))
    p_dist = np.clip(p_dist, 1e-4, 1 - 1e-4)
    M = {"test_rows": int(len(yt)), "dev_rows": int(nd), "split": "80/20 stratified; dev uses 5-fold cross-fitting",
         "delay_rate_test": float(yt.mean()), "classifier_raw": metrics(yt, p_raw), "classifier_calibrated": metrics(yt, p_cal),
         "transit_distribution_model": metrics(yt, p_dist)}
    rs = np.random.RandomState(0); boot = []
    for _ in range(300):
        i = rs.randint(0, len(yt), len(yt)); boot.append((roc_auc_score(yt[i], p_cal[i]), average_precision_score(yt[i], p_cal[i])))
    b = np.array(boot); M["bootstrap_95ci"] = {"roc_auc": np.percentile(b[:, 0], [2.5, 97.5]).tolist(), "pr_auc": np.percentile(b[:, 1], [2.5, 97.5]).tolist()}

    ablate = {}
    for name, fs in {"baseline: shipping mode only": ["is_air"], "mode + distance": ["is_air", "Distance_km"],
                     "mode + distance + festival": ["is_air", "Distance_km", "is_festival"], "selected": feats}.items():
        m = clf({**params}, fs, a, int(np.mean(iters) * 1.1), None).set_params(early_stopping_rounds=None).fit(Xd[fs], yd, verbose=False)
        ablate[name] = metrics(yt, m.predict_proba(Xt[fs])[:, 1])
    M["ablation_on_test"] = ablate

    # thresholds from OOF (never from test)
    ths = np.linspace(0.01, 0.9, 90); f1s = []
    for t in ths:
        pr = ((pcal_oof >= t) & (yd == 1)).sum() / max((pcal_oof >= t).sum(), 1); rc = ((pcal_oof >= t) & (yd == 1)).sum() / yd.sum()
        f1s.append(2 * pr * rc / (pr + rc + 1e-12))
    crit = float(ths[int(np.argmax(f1s))])
    rec = lambda t: ((pcal_oof >= t) & (yd == 1)).sum() / yd.sum()
    caution = float(max([t for t in ths if rec(t) >= 0.90] or [0.05]))
    caution = min(caution, crit * 0.5)
    pr_t = lambda t: float(((p_cal >= t) & (yt == 1)).sum() / max((p_cal >= t).sum(), 1))
    M["status_thresholds"] = {"caution": caution, "critical": crit, "rule": "critical=argmax F1 on OOF; caution=highest threshold with OOF recall>=0.90 (<= critical/2)",
                              "test_precision_at_critical": pr_t(crit), "test_recall_at_critical": float(((p_cal >= crit) & (yt == 1)).sum() / yt.sum()),
                              "test_share_flagged_caution": float((p_cal >= caution).mean()), "test_recall_at_caution": float(((p_cal >= caution) & (yt == 1)).sum() / yt.sum())}

    # expected delay when late: E[T-D | T>D] from the transit model vs naive per-mode mean
    mu_t, sg_t = mu.predict(Xt[feats]), sigma(sg, Xt[feats]); late = yt == 1
    zs = np.sort(z); exp_ex = np.full(len(yt), np.nan)
    for i in np.where(late)[0]:
        tail = zs[zs > (Dt[i] - mu_t[i]) / sg_t[i]]
        if len(tail) >= 20: exp_ex[i] = (mu_t[i] + sg_t[i] * tail - Dt[i]).mean()
    ex_true = (Tt - Dt)[late]; naive = pd.Series(ex_true).groupby(Xt.is_air.values[late]).transform("mean").values
    ok = ~np.isnan(exp_ex[late])
    M["expected_delay_hours_when_late"] = {"mae_model": float(np.abs(exp_ex[late][ok] - ex_true[ok]).mean()),
        "mae_naive_mode_mean": float(np.abs(naive[ok] - ex_true[ok]).mean()), "coverage": float(ok.mean()), "n_late": int(late.sum()),
        "note": "returned only when model P(late) >= 1%"}

    # cost model for /recommend and impact (R^2 ~0.999 per mode on this data)
    cost = {}
    for mname in ("Surface", "Air"):
        g = raw[raw.Shipment_Mode == mname]; A = np.c_[np.ones(len(g)), g.Distance_km, g.Weight_kg]
        cost[mname] = np.linalg.lstsq(A, g.Total_Shipping_Cost.values, rcond=None)[0].round(4).tolist()
    # ---- 8. save ----
    final.save_model(out / "delay_xgb.json"); mu.save_model(out / "transit_mu.json"); sg.save_model(out / "transit_sigma.json")
    (out / "calibrator.json").write_text(json.dumps(cal))
    (out / "transit_z_quantiles.json").write_text(json.dumps({"z_quantiles": np.round(zq, 4).tolist(), "p_floor": 1e-4}))
    (out / "feature_schema.json").write_text(json.dumps({
        "features": feats, "all_candidates": FE.CANDIDATES, "labels": FE.LABELS, "monotone": {f: FE.MONOTONE.get(f, 0) for f in feats},
        "categories": {"festival": FE.FESTIVALS, "partner": FE.PARTNERS, "city": FE.CITIES, "zone": FE.ZONES},
        "deadline_hours_by_mode": FE.SLA_HOURS, "cost_model_intercept_dist_weight": cost, "currency": "INR",
        "leakage_dropped": ["Transit_Time_Hours", "Actual_Delivery_Days", "Rating_Stars", "Review_Text", "Order_ID", "pincodes"],
        "ignored_by_model_no_signal": [f for f in FE.CANDIDATES if f not in feats]}, indent=2))
    aux = Path(a.aux) if a.aux else data.parent
    cfg_path = out / "context_config.json"; cfg = BCC.build(aux, cfg_path) if (aux / "Delivery_Logistics.csv").exists() else json.loads(cfg_path.read_text())
    cfg["status_thresholds"] = {"caution": caution, "critical": crit}; cfg_path.write_text(json.dumps(cfg, indent=2))
    M["params"] = params; M["features"] = feats; M["calibration"] = {"chosen": cal["method"], "cv_logloss": cal_ll}
    M["n_estimators"] = {"classifier": int(np.mean(iters) * 1.1), "transit_mu_best_iter_mean": int(np.mean(titer))}
    M["selection_trail"] = trail; M["train_seconds"] = round(time.time() - t0, 1)
    (out / "metrics.json").write_text(json.dumps(M, indent=2))
    ts = rawt.copy(); ts.insert(0, "y_true", yt); ts.insert(1, "p_raw", p_raw); ts.insert(2, "p_cal", p_cal); ts.insert(3, "p_transit_model", p_dist)
    ts["deadline_hours"] = Dt; ts.to_csv(out / "test_scores.csv", index=False)
    log(json.dumps({k: M[k] for k in ("classifier_calibrated", "transit_distribution_model", "status_thresholds", "expected_delay_hours_when_late")}, indent=1))
    log("ablation:", {k: round(v["roc_auc"], 4) for k, v in ablate.items()})
    if not a.no_analytics:
        from . import analytics
        analytics.build_all(out, Path(a.analytics), raw_cols_path=out / "test_scores.csv", full_raw=raw)
    log(f"done in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
