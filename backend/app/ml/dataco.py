#!/usr/bin/env python
"""DataCo product + timestamp layer (Saksham). ALL rows kept (180,519; asserted, zero dropped).
Learns: real-delivery-day distribution by mode (and order hour for Same Day), product/category/department effects
(empirical-Bayes shrunk + BH-FDR tested), product lead-time tables. Runtime class: LeadTime (JSON only).
Usage: python dataco.py --data ../data/DataCoSupplyChainDataset.csv"""
from __future__ import annotations
import argparse, json, os, time, warnings
from pathlib import Path
import numpy as np, pandas as pd, xgboost as xgb
from scipy.stats import norm
from sklearn.metrics import log_loss, roc_auc_score
from sklearn.model_selection import GroupShuffleSplit, StratifiedGroupKFold, StratifiedKFold
warnings.filterwarnings("ignore")

EXPECTED_ROWS = 180_519
MODE_MAP = {"Surface": "Standard Class", "Air": "First Class"}      # India app modes -> DataCo modes
SCHED = {"Same Day": 0, "First Class": 1, "Second Class": 2, "Standard Class": 4}  # scheduled days follow mode 1:1 in this data
# LEAKAGE: shipping date, Days for shipping (real), Delivery Status, Order Status are only known after dispatch ->
# used ONLY to build the target (real days). Customer*/Order Region/Market/geo excluded (US-centric, not India).
CANDS = ["mode", "scheduled_days", "hour", "dow", "month", "is_weekend", "department", "category", "product",
         "quantity", "item_total", "discount_rate"]


def log(*a): print(f"[{time.strftime('%H:%M:%S')}]", *a, flush=True)


def load(path):
    d = pd.read_csv(path, encoding="latin-1")
    n0 = len(d); assert n0 == EXPECTED_ROWS, f"expected {EXPECTED_ROWS} rows, got {n0}"
    od = pd.to_datetime(d["order date (DateOrders)"], format="%m/%d/%Y %H:%M")
    sd = pd.to_datetime(d["shipping date (DateOrders)"], format="%m/%d/%Y %H:%M")
    f = pd.DataFrame({"mode": d["Shipping Mode"], "scheduled_days": d["Days for shipment (scheduled)"].astype(float),
                      "hour": od.dt.hour, "dow": od.dt.dayofweek, "month": od.dt.month, "is_weekend": (od.dt.dayofweek >= 5).astype(int),
                      "department": d["Department Name"], "category": d["Category Name"], "product": d["Product Name"],
                      "quantity": d["Order Item Quantity"].astype(float), "item_total": d["Order Item Total"].astype(float),
                      "discount_rate": d["Order Item Discount Rate"].astype(float)})
    y_off = d["Late_delivery_risk"].astype(int).values; real = d["Days for shipping (real)"].astype(int).values
    lag_days = ((sd - od).dt.total_seconds() / 86400).values
    return f, y_off, real, lag_days, n0, d["Delivery Status"].values, d["Order Id"].values  # rows of one order share outcome -> always split by order


def encode(f, cats):
    X = f.copy()
    for c in ("mode", "department", "category", "product"): X[c] = X[c].map({v: i for i, v in enumerate(cats[c])}).astype("float32")
    return X[CANDS]


def cv_ll(X, y, feats, a, k=3, groups=None):  # returns per-fold logloss; GROUPED by order id (no order spans train/val)
    ls = []
    cv = StratifiedGroupKFold(k, shuffle=True, random_state=a.seed).split(X, y, groups) if groups is not None else StratifiedKFold(k, shuffle=True, random_state=a.seed).split(X, y)
    for tr, va in cv:
        m = xgb.XGBClassifier(n_estimators=300, learning_rate=0.15, max_depth=4, tree_method="hist", eval_metric="logloss", n_jobs=a.jobs,
                              early_stopping_rounds=30, random_state=a.seed).fit(X.iloc[tr][feats], y[tr], eval_set=[(X.iloc[va][feats], y[va])], verbose=False)
        ls.append(m.best_score)
    return np.array(ls)


def forward_select(X, y, a, groups=None, min_gain=3e-4):
    chosen, best, trail, rem, prev_fl = [], np.inf, [], list(CANDS), None
    while rem:
        sc = {f: cv_ll(X, y, chosen + [f], a, groups=groups) for f in rem}; f, fl = min(sc.items(), key=lambda kv: kv[1].mean())
        gain = best - fl.mean() if chosen else np.inf
        wins = int((prev_fl - fl > 0).sum()) if chosen else 3
        trail.append({"tried": {k: round(float(v.mean()), 5) for k, v in sc.items()}, "best": f, "logloss": round(float(fl.mean()), 5), "gain": None if not chosen else round(float(gain), 5)})
        if chosen and (gain < min_gain or wins < 3): trail[-1]["stopped"] = True; break   # must win on ALL 3 folds
        chosen.append(f); rem.remove(f); best = fl.mean(); prev_fl = fl; log(f"  select +{f}: cv logloss {best:.5f}")
    return chosen, trail


def lead_tables(f, real):
    """P(real days | mode) and, for Same Day, P(real days | order hour). Empirical, all rows."""
    t = {"by_mode": {}, "same_day_by_hour": {}}
    for m, g in f.groupby("mode"):
        r = real[g.index]; t["by_mode"][m] = {str(d): round(float((r == d).mean()), 5) for d in range(0, 7)} | {"n": int(len(g))}
    g = f[f["mode"] == "Same Day"]
    for h in range(24):
        r = real[g.index[g.hour == h]]
        if len(r): t["same_day_by_hour"][str(h)] = {str(d): round(float((r == d).mean()), 5) for d in (0, 1)} | {"n": int(len(r))}
    return t


def p_exp_rows(f, real, t):
    """expected late prob per row from the (mode[, hour]) table at the row's own scheduled days."""
    p = np.zeros(len(f))
    for m, g in f.groupby("mode"):
        dist = np.array([t["by_mode"][m][str(d)] for d in range(7)]); s = SCHED[m]
        if m == "Same Day":
            for h, gg in g.groupby("hour"):
                dh = t["same_day_by_hour"][str(h)]; p[f.index.get_indexer(gg.index)] = sum(dh[str(d)] for d in (0, 1) if d > s)
        else: p[f.index.get_indexer(g.index)] = dist[np.arange(7) > s].sum()
    return p


def bh(p):
    p = np.asarray(p, float); o = np.argsort(p); m = len(p); q = np.empty(m)
    q[o] = np.minimum.accumulate((p[o] * m / (np.arange(m) + 1))[::-1])[::-1]
    return np.clip(q, 0, 1)


def effects(f, y, pe, groups):
    """One-step logistic effect of each group beyond mode/hour: delta=(O-E)/V, se=1/sqrt(V).
    DerSimonian-Laird tau^2 -> empirical-Bayes shrink to 0 effect; BH-FDR across groups of a level."""
    out = []
    for lvl in ("department", "category", "product"):
        df = pd.DataFrame({"k": f[lvl].values, "y": y, "e": pe, "v": pe * (1 - pe), "o": groups, "r": y - pe})
        g = df.groupby("k").agg(n=("y", "size"), O=("y", "sum"), E=("e", "sum"), V=("v", "sum"))
        rob = (df.groupby(["k", "o"]).r.sum() ** 2).groupby(level=0).sum()          # cluster-robust (by order): items of one order are not independent
        g["delta"] = (g.O - g.E) / g.V.clip(lower=1e-9); g["se"] = np.sqrt(rob.reindex(g.index)) / g.V.clip(lower=1e-9)
        w = 1 / g.se ** 2; mu = (g.delta * w).sum() / w.sum(); Q = float((w * (g.delta - mu) ** 2).sum())
        tau2 = max((Q - (len(g) - 1)) / float(w.sum() - (w ** 2).sum() / w.sum()), 0.0)
        g["shrink"] = tau2 / (tau2 + g.se ** 2) if tau2 > 0 else 0.0
        g["delta_shrunk"] = g.shrink * g.delta; g["z"] = g.delta / g.se; g["p"] = 2 * (1 - norm.cdf(g.z.abs())); g["q"] = bh(g.p.values)
        g["level"] = lvl; g["tau2"] = tau2; g["Q"] = Q; out.append(g.reset_index())
    return pd.concat(out, ignore_index=True)


def main():
    ml_dir = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(); ap.add_argument("--data", default=str(ml_dir.parents[2] / "data" / "DataCoSupplyChainDataset.csv"))
    ap.add_argument("--out", default=str(ml_dir / "models")); ap.add_argument("--analytics", default=str(ml_dir / "analytics"))
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 1); ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--skip-select", action="store_true"); a = ap.parse_args(); t0 = time.time()
    out, an = Path(a.out), Path(a.analytics); out.mkdir(exist_ok=True, parents=True); an.mkdir(exist_ok=True, parents=True)
    f, y_off, real, lag, n0, status, oid = load(a.data)
    y = (real > f.scheduled_days.values).astype(int)   # PHYSICAL late: real days > scheduled days (clean target)
    cats = {c: sorted(f[c].unique().tolist()) for c in ("mode", "department", "category", "product")}
    X = encode(f, cats); log(f"rows loaded={n0} used={len(f)} dropped=0 | physical late={y.mean():.4f} official label late={y_off.mean():.4f}")
    canc = status == "Shipping canceled"
    chk = {"label_equals_real_gt_scheduled": float((y == y_off).mean()),
           "all_label_mismatches_are_canceled_orders": bool((y != y_off)[~canc].sum() == 0), "canceled_rows": int(canc.sum()),
           "canceled_rows_official_label_late_rate": float(y_off[canc].mean()), "canceled_rows_physically_late_rate": float(y[canc].mean()),
           "shipping_date_minus_order_date_equals_real_days": float((np.round(lag) == real).mean()),
           "scheduled_days_follow_mode_1to1": bool(f.groupby("mode").scheduled_days.nunique().max() == 1)}
    log("checks", chk)

    strat = pd.factorize(f["mode"].astype(str) + "_" + pd.Series(y).astype(str))[0]
    idx_dev, idx_te = next(StratifiedGroupKFold(5, shuffle=True, random_state=a.seed).split(X, strat, oid))   # ~80/20, whole orders on one side
    assert not set(oid[idx_dev]) & set(oid[idx_te]), "order leaked across dev/test"; gd = oid[idx_dev]
    Xd, yd, Xt, yt = X.iloc[idx_dev].reset_index(drop=True), y[idx_dev], X.iloc[idx_te].reset_index(drop=True), y[idx_te]
    yto = y_off[idx_te]
    feats, trail = (["mode", "hour"], []) if a.skip_select else forward_select(Xd, yd, a, gd)
    log("selected:", feats)

    # tables + effects learned on DEV only
    fd = f.iloc[idx_dev].reset_index(drop=True); rd = real[idx_dev]; T = lead_tables(fd, rd); pe_d = p_exp_rows(fd, rd, T)
    ft = f.iloc[idx_te].reset_index(drop=True); pe_t = p_exp_rows(ft, real[idx_te], T)
    m = xgb.XGBClassifier(n_estimators=2000, learning_rate=0.05, max_depth=4, tree_method="hist", eval_metric="logloss", n_jobs=a.jobs, early_stopping_rounds=50, random_state=a.seed)
    itr, iva = next(GroupShuffleSplit(1, test_size=0.15, random_state=a.seed).split(Xd, yd, gd))
    m.fit(Xd.iloc[itr][feats], yd[itr], eval_set=[(Xd.iloc[iva][feats], yd[iva])], verbose=False)
    pt = m.predict_proba(Xt[feats])[:, 1]; m.save_model(out / "dataco_clf.json")
    modeonly = ft["mode"].map(fd.assign(y=yd).groupby("mode").y.mean()).values
    cl = lambda p: np.clip(p, 1e-4, 1 - 1e-4); ev = lambda p: {"auc_vs_physical_late": float(roc_auc_score(yt, p)), "logloss_vs_physical_late": float(log_loss(yt, cl(p))), "auc_vs_official_label": float(roc_auc_score(yto, p))}
    M = {"rows": {"loaded": n0, "used_for_learning": n0, "dropped": 0, "train_dev": int(len(idx_dev)), "test": int(len(idx_te)), "orders_total": int(len(set(oid))), "orders_dev": int(len(set(gd))), "orders_test": int(len(set(oid[idx_te]))), "order_overlap_dev_test": 0}, "checks": chk,
         "target": "physical late = Days for shipping (real) > Days for shipment (scheduled); official Late_delivery_risk reported as secondary (canceled orders always labelled 0)",
         "selected_features": feats, "selection_trail": trail, "n_estimators": int(m.best_iteration + 1),
         "test": {"xgb_selected": ev(pt), "table_mode_hour": ev(pe_t), "baseline_mode_only": ev(modeonly)},
         "interpretation": "real delivery days are ~uniform random within mode in this data; only mode + Same-Day noon cutoff carry signal"}

    E = effects(fd, yd, pe_d, gd)
    E["sig"] = E.q < 0.05
    M["product_effects"] = {l: {"groups": int((E.level == l).sum()), "tau2_between_group_variance": float(E[E.level == l].tau2.iloc[0]),
                                "significant_after_BH_0.05": int(E[(E.level == l)].sig.sum())} for l in ("department", "category", "product")}
    # tables for UI: lead time per product (all rows, descriptive), shrunk multiplier (dev-learned)
    rows = []
    for lvl, col in (("department", "department"), ("category", "category"), ("product", "product")):
        g = f.assign(y=y, real=real).groupby(col)
        for k, gg in g:
            e = E[(E.level == lvl) & (E["k"] == k)].iloc[0]; mm = gg.groupby("mode").real.mean().round(2).to_dict()
            rows.append({"level": lvl, "name": k, "n": int(len(gg)), "late_rate": round(float(gg.y.mean()), 4), "mean_real_days_by_mode": mm,
                         "odds_multiplier_shrunk": round(float(np.exp(e.delta_shrunk)), 4), "odds_multiplier_raw": round(float(np.exp(e.delta)), 4),
                         "q_value": round(float(e.q), 4), "significant": bool(e.sig)})
    (an / "product_lead_times.json").write_text(json.dumps({"note": "Late rate/lead days are descriptive (all 180,519 rows). Multipliers are learned beyond mode, shrunk to 1 (empirical Bayes), BH-tested.", "rows": rows}))
    hr = f.assign(y=y).groupby(["mode", "hour"]).y.mean().unstack(0).round(4)
    (an / "hour_effect.json").write_text(json.dumps({"hours": hr.index.tolist(), "late_rate_by_mode": {c: hr[c].tolist() for c in hr.columns}, "note": "Same Day: orders at/after the cutoff hour always ship next day"}))
    (an / "lead_time_by_mode.json").write_text(json.dumps(T))
    prod_mult = {r["name"]: r["odds_multiplier_shrunk"] for r in rows if r["level"] == "product"}
    cat_mult = {r["name"]: r["odds_multiplier_shrunk"] for r in rows if r["level"] == "category"}
    dep_mult = {r["name"]: r["odds_multiplier_shrunk"] for r in rows if r["level"] == "department"}
    cutoff = next((int(h) for h in sorted(T["same_day_by_hour"], key=int) if T["same_day_by_hour"][h]["1"] > 0.5), None)
    (out / "dataco_layer.json").write_text(json.dumps({"mode_map_india_to_dataco": MODE_MAP, "scheduled_days_by_mode": SCHED, "lead_tables": T,
        "same_day_cutoff_hour": cutoff, "multipliers": {"product": prod_mult, "category": cat_mult, "department": dep_mult},
        "only_apply_multiplier_if_significant": True, "significant": {r["name"]: r["significant"] for r in rows},
        "note": "Learned on DataCo (global/US retail). Different geography from India: used for lead-time shape, cutoff rule and product effects only."}))
    M["same_day_cutoff_hour"] = cutoff; M["train_seconds"] = round(time.time() - t0, 1)
    (out / "dataco_metrics.json").write_text(json.dumps(M, indent=2)); log(json.dumps({k: M[k] for k in ("rows", "checks", "selected_features", "test", "product_effects", "same_day_cutoff_hour")}, indent=1)); log("done")


class LeadTime:
    """Runtime (JSON only). P(late), expected days, and scheduled-days recommendation for ANY scheduled days."""
    def __init__(self, model_dir="models"):
        j = json.loads((Path(model_dir) / "dataco_layer.json").read_text()); self.j = j; self.T = j["lead_tables"]

    def dist(self, mode, hour=None):
        m = MODE_MAP.get(mode, mode)
        if m == "Same Day" and hour is not None and str(int(hour)) in self.T["same_day_by_hour"]:
            d = self.T["same_day_by_hour"][str(int(hour))]
        else: d = self.T["by_mode"][m]
        return np.array([d.get(str(k), 0.0) for k in range(7)])

    def p_late(self, mode, scheduled_days=None, hour=None):
        m = MODE_MAP.get(mode, mode); s = SCHED[m] if scheduled_days is None else scheduled_days
        return float(self.dist(mode, hour)[np.arange(7) > s].sum())

    def multiplier(self, department=None, category=None, product=None):
        """Odds multiplier from product hierarchy: most specific SIGNIFICANT level wins, else 1.0."""
        for lvl, k in (("product", product), ("category", category), ("department", department)):
            if k and self.j["significant"].get(k) and k in self.j["multipliers"][lvl]: return float(self.j["multipliers"][lvl][k])
        return 1.0

    def estimate(self, mode, scheduled_days=None, order_time=None, department=None, category=None, product=None, targets=(0.9, 0.95)):
        hour = pd.Timestamp(order_time).hour if order_time else None; d = self.dist(mode, hour); m = MODE_MAP.get(mode, mode)
        s = SCHED[m] if scheduled_days is None else scheduled_days; late_after = {int(x): float(d[np.arange(7) > x].sum()) for x in range(0, 7)}
        rec = {str(t): next((x for x in range(0, 8) if (late_after.get(x, 0.0)) <= 1 - t), 7) for t in targets}
        return {"dataco_mode": m, "scheduled_days": s, "p_late": late_after.get(int(s), 0.0), "real_days_distribution": {str(i): round(float(v), 4) for i, v in enumerate(d)},
                "expected_real_days": float((np.arange(7) * d).sum()), "p_late_by_scheduled_days": {str(k): round(v, 4) for k, v in late_after.items()},
                "scheduled_days_for_on_time_target": rec, "product_odds_multiplier": self.multiplier(department, category, product),
                "same_day_cutoff_hour": self.j["same_day_cutoff_hour"] if m == "Same Day" else None}


if __name__ == "__main__":
    main()
