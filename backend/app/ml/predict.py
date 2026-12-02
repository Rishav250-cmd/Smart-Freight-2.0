"""Serving layer for Rishav: `Engine(model_dir)`. Pure functions of (record, context) -> JSON-ready dicts.
Headline delay % = calibrated XGBoost (default deadline). Context layer = transparent odds multipliers.
What-if / custom deadline / traffic use the transit-time distribution model: P(T > deadline)."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np, pandas as pd, shap, xgboost as xgb
from . import features as FE
from .dataco import LeadTime

ODDS = lambda p: cl(p) / (1 - cl(p))
PROB = lambda o: o / (1 + o)
cl = lambda p, lo=1e-5, hi=1 - 1e-5: np.clip(p, lo, hi)


class Engine:
    def __init__(self, model_dir="models"):
        d = Path(model_dir); L = lambda n: json.loads((d / n).read_text())
        self.schema, self.cal, self.cfg = L("feature_schema.json"), L("calibrator.json"), L("context_config.json")
        self.feats = self.schema["features"]
        zq = L("transit_z_quantiles.json"); self.zq, self.zgrid, self.pfloor = np.array(zq["z_quantiles"]), np.linspace(0, 1, len(zq["z_quantiles"])), zq["p_floor"]
        self.clf = xgb.XGBClassifier(); self.clf.load_model(str(d / "delay_xgb.json"))
        self.mu = xgb.XGBRegressor(); self.mu.load_model(str(d / "transit_mu.json"))
        self.sg = xgb.XGBRegressor(); self.sg.load_model(str(d / "transit_sigma.json"))
        self.expl = shap.TreeExplainer(self.clf)
        self.thr = self.cfg["status_thresholds"]
        self.lt = LeadTime(model_dir) if (d / "dataco_layer.json").exists() else None

    # ---------- core ----------
    def X(self, rec: dict) -> pd.DataFrame: return FE.build(FE.record_to_frame(rec))[self.feats]

    def calibrate(self, p):
        c = self.cal; p = cl(np.asarray(p, float))
        if c["method"] == "platt": return 1 / (1 + np.exp(-(c["a"] * np.log(p / (1 - p)) + c["b"])))
        if c["method"] == "isotonic": return np.interp(p, c["x"], c["y"])
        return p

    def p_base(self, X) -> np.ndarray: return self.calibrate(self.clf.predict_proba(X)[:, 1])

    def p_late(self, X, deadline_hours, shift_hours=0.0) -> np.ndarray:
        """P(transit > deadline) from the transit-time distribution model (supports any mode/deadline/shift)."""
        mu = self.mu.predict(X) + shift_hours; s = np.maximum(self.sg.predict(X), 0.5)
        return np.clip(1 - np.interp((np.asarray(deadline_hours) - mu) / s, self.zq, self.zgrid), self.pfloor, 1 - self.pfloor)

    def expected_excess_hours(self, X, deadline_hours):
        """E[hours late | late]; None if P(late) < 1% (data cannot support it)."""
        mu = float(self.mu.predict(X)[0]); s = float(max(self.sg.predict(X)[0], 0.5))
        tail = self.zq[self.zq > (deadline_hours - mu) / s]
        return float((mu + s * tail - deadline_hours).mean()) if len(tail) >= 40 else None

    # ---------- context layer ----------
    def weather_multiplier(self, points):
        w = self.cfg["weather"]; mult = w["class_odds_multiplier"]; logs, classes = [], []
        for p in points or []:
            weather_code = p.get("weather_code")
            code = int(weather_code) if weather_code is not None else 0
            c = w["wmo_to_class"].get(str(code), "clear")
            precipitation_mm = p.get("precipitation_mm") or 0
            wind_gusts_kmh = p.get("wind_gusts_kmh") or 0
            if c in ("rain", "drizzle") and precipitation_mm >= w["rain_heavy_mm_per_h"]: c = "storm"
            if wind_gusts_kmh >= w["gust_storm_kmh"]: c = "storm"
            classes.append(c); logs.append(np.log(mult[c]))
        if not logs: return 1.0, []
        a = w["route_aggregation"]; agg = a["worst_point_weight"] * max(logs) + a["mean_weight"] * np.mean(logs)
        return float(np.exp(w["damping_on_log_odds"] * agg)), classes

    def traffic_ratio(self, traffic):
        if not traffic: return 1.0
        if traffic.get("ratio"): r = float(traffic["ratio"])
        elif traffic.get("speed_intervals"):  # Routes API speedReadingIntervals: [{category, distance_m}]
            sl = self.cfg["traffic"]["speed_category_slowdown"]; tot = sum(i["distance_m"] for i in traffic["speed_intervals"]) or 1
            r = sum(sl.get(i["category"], 1.0) * i["distance_m"] for i in traffic["speed_intervals"]) / tot
        else: return 1.0
        return float(min(max(r, 1.0), self.cfg["traffic"]["ratio_cap"]))

    def traffic_multiplier(self, X, deadline, ratio):
        if ratio <= 1.0: return 1.0
        mu = float(self.mu.predict(X)[0]); shift = self.cfg["traffic"]["exposure_share"] * (ratio - 1) * mu
        p0, p1 = float(self.p_late(X, deadline)[0]), float(self.p_late(X, deadline, shift)[0])
        return float(ODDS(p1) / ODDS(p0))

    def status(self, p): return "critical" if p >= self.thr["critical"] else "caution" if p >= self.thr["caution"] else "stable"

    # ---------- public API ----------
    def assess(self, rec, weather_points=None, traffic=None, news=None, scheduled_days=None, with_shap=True, product=None) -> dict:
        """product: {department, category, product} -> DataCo-learned odds multiplier (1.0 unless statistically significant)."""
        X = self.X(rec); deadline = float(scheduled_days) * 24 if scheduled_days is not None else float(FE.sla_hours([rec["Shipment_Mode"]])[0])
        default_deadline = deadline == float(FE.sla_hours([rec["Shipment_Mode"]])[0])
        p0 = float(self.p_base(X)[0]) if default_deadline else float(self.p_late(X, deadline)[0])
        wm, wclasses = self.weather_multiplier(weather_points)
        ratio = self.traffic_ratio(traffic); tm = self.traffic_multiplier(X, deadline, ratio)
        nm = self.cfg["news"]["severity_odds_multiplier"].get((news or {}).get("severity", "none"), 1.0)
        pm = self.lt.multiplier(**(product or {})) if self.lt else 1.0
        prod, cap = wm * tm * nm * pm, self.cfg["max_total_multiplier"]
        if prod > cap: f = np.log(cap) / np.log(prod); wm, tm, nm, pm = wm ** f, tm ** f, nm ** f, pm ** f  # cap, keep proportions
        o, prev, br = ODDS(p0), p0, {"base": p0 * 100}
        for k, m in (("weather", wm), ("traffic", tm), ("news", nm), ("product", pm)):
            o *= m; cur = float(PROB(o)); br[k] = (cur - prev) * 100; prev = cur
        p = float(prev); ex = self.expected_excess_hours(X, deadline) if p >= 0.01 else None
        out = {"delay_pct": round(p * 100, 2), "base_pct": round(p0 * 100, 2), "status": self.status(p),
               "breakdown_pp": {k: round(v, 2) for k, v in br.items()}, "multipliers": {"weather": round(wm, 3), "traffic": round(tm, 3), "news": round(nm, 3), "product": round(pm, 3)},
               "weather_classes": wclasses, "traffic_ratio": round(ratio, 3), "deadline_hours": deadline,
               "expected_delay_hours_if_late": None if ex is None else round(ex, 1),
               "rule_based_layers": ["weather", "traffic", "news"], "learned_layers": ["product (DataCo)"], "base_model": "calibrated XGBoost" if default_deadline else "transit-time distribution"}
        if with_shap: out["shap_top5"] = self.shap_top5(X)
        return out

    def shap_top5(self, X, k=5):
        v = np.asarray(self.expl.shap_values(X))[0]; lab = self.schema["labels"]
        return [{"feature": f, "label": lab.get(f, f), "value": float(X[f].iloc[0]), "shap_log_odds": round(float(s), 4)}
                for f, s in sorted(zip(self.feats, v), key=lambda t: -abs(t[1]))[:k]]

    def whatif(self, rec, changes: dict, **ctx) -> dict:
        """changes: any of Shipment_Mode, scheduled_days, departure_time. Deadline stays the PROMISED one unless scheduled_days changes it
        (a mode upgrade does not shorten the customer's deadline). Delta from the transit model, applied to the headline odds."""
        base = self.assess(rec, with_shap=False, **ctx)
        r2 = {**rec, **{k: v for k, v in changes.items() if k in ("Shipment_Mode", "departure_time")}}
        if "departure_time" in changes: r2["Festival_Peak"] = None
        r2.setdefault("Festival_Peak", rec.get("Festival_Peak"))
        D0 = base["deadline_hours"]; D1 = float(changes["scheduled_days"]) * 24 if "scheduled_days" in changes else D0
        X0, X1 = self.X(rec), self.X(r2)
        ratio = ODDS(float(self.p_late(X1, D1)[0])) / ODDS(float(self.p_late(X0, D0)[0]))
        p = float(PROB(ODDS(base["delay_pct"] / 100) * ratio))
        return {"baseline_pct": base["delay_pct"], "scenario_pct": round(p * 100, 2), "delta_pp": round(p * 100 - base["delay_pct"], 2),
                "status": self.status(p), "deadline_hours": D1, "changes": changes}

    def cost_estimate(self, mode, km, kg):
        b = self.schema["cost_model_intercept_dist_weight"][mode]; return float(b[0] + b[1] * km + b[2] * kg)

    def lead_time(self, rec, product=None, scheduled_days=None) -> dict:
        """DataCo layer: real-delivery-day distribution, P(late) for ANY scheduled days, noon cutoff, days needed for a 90/95% on-time target.
        Mode map: Surface->Standard Class, Air->First Class (or pass a DataCo mode name directly, e.g. 'Same Day')."""
        return self.lt.estimate(rec["Shipment_Mode"], scheduled_days=scheduled_days, order_time=rec.get("order_time") or rec.get("departure_time"), **(product or {}))
