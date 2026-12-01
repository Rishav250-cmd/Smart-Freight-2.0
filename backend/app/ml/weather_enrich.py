#!/usr/bin/env python
"""Stretch #13: historical-weather enrichment of the DataCo training data (Saksham).
Open-Meteo archive (free, no key) per ~1-degree grid cell, daily values, cached to parquet. Then asks ONE question:
does weather add signal beyond mode + order hour (CV logloss, must win on all 3 folds)? Adopt only if yes.
Run on a machine WITH internet:   python weather_enrich.py --data ../data/DataCoSupplyChainDataset.csv
Pipeline self-test (no internet):  python weather_enrich.py --selftest
Caveat: DataCo Latitude/Longitude = CUSTOMER location, not the route; weather is a proxy for conditions at the delivery end."""
from __future__ import annotations
import argparse, json, time, urllib.request, urllib.parse
from pathlib import Path
import numpy as np, pandas as pd
from . import dataco as DC

API = "https://archive-api.open-meteo.com/v1/archive"
DAILY = "weather_code,precipitation_sum,wind_gusts_10m_max,temperature_2m_max"
WMO_SEV = {**{c: 0.0 for c in (0, 1, 2, 3)}, **{c: 0.7 for c in (45, 48)}, **{c: 0.5 for c in (51, 53, 55, 56, 57)},
           **{c: 1.0 for c in (61, 63, 65, 66, 67, 80, 81, 82)}, **{c: 1.2 for c in (71, 73, 75, 77, 85, 86, 95, 96, 99)}}  # ~ log odds multipliers in context_config


def fetch_cell(lat, lon, start, end, tries=4):
    q = urllib.parse.urlencode({"latitude": lat, "longitude": lon, "start_date": start, "end_date": end, "daily": DAILY, "timezone": "UTC"})
    for k in range(tries):
        try:
            with urllib.request.urlopen(f"{API}?{q}", timeout=30) as r: j = json.load(r)["daily"]
            return pd.DataFrame(j).rename(columns={"time": "date"})
        except Exception as e:
            time.sleep(2 ** k)
    raise RuntimeError(f"Open-Meteo failed for {lat},{lon}")


def mock_cell(lat, lon, start, end, seed=0):
    rs = np.random.RandomState(abs(hash((round(lat), round(lon), seed))) % 2**31); dates = pd.date_range(start, end)
    return pd.DataFrame({"date": dates.strftime("%Y-%m-%d"), "weather_code": rs.choice([0, 3, 45, 63, 95], len(dates), p=[.5, .25, .05, .15, .05]),
                         "precipitation_sum": rs.gamma(1, 3, len(dates)), "wind_gusts_10m_max": rs.gamma(5, 6, len(dates)), "temperature_2m_max": rs.normal(22, 8, len(dates))})


def weather_table(cells, start, end, cache: Path | None, mock=False):
    if cache and cache.exists() and not mock: W = pd.read_parquet(cache)
    else:
        parts = []
        for i, (la, lo) in enumerate(cells):
            t = (mock_cell if mock else fetch_cell)(la, lo, start, end); t["glat"], t["glon"] = la, lo; parts.append(t)
            if not mock and i % 20 == 0: print(f"  fetched {i + 1}/{len(cells)} cells", flush=True)
            if not mock: time.sleep(0.2)
        W = pd.concat(parts, ignore_index=True)
        if cache and not mock: W.to_parquet(cache)
    W["weather_sev"] = W.weather_code.map(WMO_SEV).fillna(0.0).astype("float32")
    W["storm_day"] = ((W.weather_sev >= 1.0) | (W.wind_gusts_10m_max >= 60) | (W.precipitation_sum >= 20)).astype("float32")
    return W


def enrich(f, W, grid):
    od = pd.to_datetime(f["_od"]).dt.strftime("%Y-%m-%d")
    k = pd.DataFrame({"glat": (f["_lat"] / grid).round() * grid, "glon": (f["_lon"] / grid).round() * grid, "date": od})
    m = k.merge(W, on=["glat", "glon", "date"], how="left")
    return m[["weather_sev", "storm_day", "precipitation_sum", "wind_gusts_10m_max", "temperature_2m_max"]].astype("float32").reset_index(drop=True)


def evaluate(X, y, base, extra, a, groups=None, min_gain=3e-4):
    ref = DC.cv_ll(X, y, base, a, groups=groups); rep = {"base": base, "base_logloss": round(float(ref.mean()), 5), "candidates": {}, "adopted": []}
    cur, cur_fl = list(base), ref
    for c in extra:
        fl = DC.cv_ll(X, y, cur + [c], a, groups=groups); wins = int((cur_fl - fl > 0).sum()); gain = float(cur_fl.mean() - fl.mean())
        rep["candidates"][c] = {"gain": round(gain, 5), "fold_wins": wins}
        if gain >= min_gain and wins == 3: cur.append(c); cur_fl = fl; rep["adopted"].append(c)
    return rep


def run(a):
    f, y_off, real, lag, n0, status, oid = DC.load(a.data); y = (real > f.scheduled_days.values).astype(int)
    raw = pd.read_csv(a.data, encoding="latin-1", usecols=["Latitude", "Longitude", "order date (DateOrders)"])
    f["_od"] = pd.to_datetime(raw["order date (DateOrders)"], format="%m/%d/%Y %H:%M"); f["_lat"], f["_lon"] = raw.Latitude.values, raw.Longitude.values
    cats = {c: sorted(f[c].unique().tolist()) for c in ("mode", "department", "category", "product")}; X = DC.encode(f, cats)
    g = a.grid; cells = sorted({(round(la / g) * g, round(lo / g) * g) for la, lo in zip(f._lat, f._lon)})
    print(f"rows={len(f)} (none dropped) | grid cells={len(cells)} | dates {f._od.min().date()}..{f._od.max().date()}")
    W = weather_table(cells, str(f._od.min().date()), str(f._od.max().date()), Path(a.cache), mock=a.mock)
    E = enrich(f, W, g); cov = float(E.weather_sev.notna().mean()); print(f"weather coverage={cov:.3f}")
    X = pd.concat([X.reset_index(drop=True), E.fillna(-1)], axis=1)
    return X, y, f, cov, oid


def selftest(a):
    """No internet. (1) null: random weather must NOT be adopted. (2) planted: if weather really drove delays, it MUST be adopted."""
    f, y_off, real, lag, n0, st, oid = DC.load(a.data); y = (real > f.scheduled_days.values).astype(int)
    rs = np.random.RandomState(1); n = len(f)
    cats = {c: sorted(f[c].unique().tolist()) for c in ("mode", "department", "category", "product")}; X = DC.encode(f, cats)
    X["weather_sev"] = rs.choice([0, 0.5, 1.0, 1.2], n, p=[.7, .1, .15, .05]).astype("float32"); X["storm_day"] = (X.weather_sev >= 1).astype("float32")
    a.seed = 42
    sub = rs.choice(n, 60000, replace=False); Xs, ys, gs = X.iloc[sub].reset_index(drop=True), y[sub], oid[sub]
    null = evaluate(Xs, ys, ["mode", "hour"], ["weather_sev", "storm_day"], a, gs)
    yp = ys.copy(); flip = (Xs.storm_day.values == 1) & (rs.rand(len(ys)) < 0.25) & (Xs["mode"].values != 0); yp[flip] = 1     # planted: storms push 25% of on-time to late
    planted = evaluate(Xs, yp, ["mode", "hour"], ["weather_sev", "storm_day"], a, gs)
    ok = (not null["adopted"]) and bool(planted["adopted"]); print(json.dumps({"null": null, "planted": planted, "selftest_pass": ok}, indent=1)); return ok


if __name__ == "__main__":
    import os
    ml_dir = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(); ap.add_argument("--data", default=str(ml_dir.parents[2] / "data" / "DataCoSupplyChainDataset.csv")); ap.add_argument("--cache", default=str(ml_dir / "models" / "weather_cache.parquet"))
    ap.add_argument("--grid", type=float, default=1.0); ap.add_argument("--mock", action="store_true"); ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--out", default=str(ml_dir / "models" / "weather_enrichment_report.json")); ap.add_argument("--jobs", type=int, default=os.cpu_count() or 1); ap.add_argument("--seed", type=int, default=42)
    a = ap.parse_args()
    if a.selftest: raise SystemExit(0 if selftest(a) else 1)
    X, y, f, cov, oid = run(a)
    rep = evaluate(X, y, ["mode", "hour"], ["weather_sev", "storm_day", "precipitation_sum", "wind_gusts_10m_max", "temperature_2m_max"], a, oid)
    rep.update({"coverage": cov, "caveat": "DataCo coordinates are customer locations, not routes; weather is a proxy", "mock": a.mock})
    Path(a.out).write_text(json.dumps(rep, indent=2)); print(json.dumps(rep, indent=1))
