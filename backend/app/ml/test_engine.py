"""Behavioural smoke tests for the serving layer (run: python test_engine.py). Exit 1 on failure."""
import sys, time, numpy as np
from .predict import Engine
from .festival import festival_for

from pathlib import Path

ML_DIR = Path(__file__).resolve().parent
e = Engine(str(ML_DIR / "models")); F = []; LAT = {}
def t(name, ok, d=""):
    print(("PASS " if ok else "FAIL ") + name + (f" [{d}]" if not ok and d else "")); F.append(ok)
base = {"Shipment_Mode": "Surface", "Distance_km": 2100, "departure_time": "2026-11-05T09:00:00"}      # Diwali window, long surface route
calm = {**base, "departure_time": "2026-12-10T09:00:00"}
A = lambda r, **k: e.assess(r, with_shap=False, **k)

r = A(base); t("response keys", {"delay_pct", "status", "breakdown_pp", "multipliers", "shap_top5"} <= set(e.assess(base)))
t("delay_pct in [0,100]", 0 <= r["delay_pct"] <= 100)
t("breakdown sums to delay_pct", abs(sum(r["breakdown_pp"].values()) - r["delay_pct"]) < 0.02, r["breakdown_pp"])
t("festival festival_for", festival_for("2026-11-05") == "Diwali Peak" and festival_for("2026-12-10") == "None")
t("festival raises risk", A(base)["delay_pct"] > A(calm)["delay_pct"])
d = [A({**base, "Distance_km": k})["delay_pct"] for k in (200, 800, 1400, 2000, 2400)]; t("risk non-decreasing in distance", all(np.diff(d) >= -1e-6), d)
w = lambda c, pr=0: [{"weather_code": c, "precipitation_mm": pr}]
t("weather: storm > rain > clear", A(base, weather_points=w(95))["delay_pct"] > A(base, weather_points=w(63))["delay_pct"] > A(base, weather_points=w(0))["delay_pct"] - 1e-9)
t("weather: clear == no weather", abs(A(base, weather_points=w(0))["delay_pct"] - r["delay_pct"]) < 1e-6)
t("traffic: jam raises risk", A(base, traffic={"ratio": 1.6})["delay_pct"] > r["delay_pct"])
t("traffic: ratio<=1 is neutral", abs(A(base, traffic={"ratio": 0.9})["delay_pct"] - r["delay_pct"]) < 1e-6)
t("traffic via speed intervals", A(base, traffic={"speed_intervals": [{"category": "TRAFFIC_JAM", "distance_m": 1e6}]})["delay_pct"] > r["delay_pct"])
t("news raises risk", A(base, news={"severity": "high"})["delay_pct"] > r["delay_pct"])
ex = A(base, weather_points=w(99, 30), traffic={"ratio": 2.5}, news={"severity": "high"}); t("multiplier cap holds", np.prod(list(ex["multipliers"].values())) <= e.cfg["max_total_multiplier"] + 1e-6, ex["multipliers"])
t("rule-based layers declared", ex["rule_based_layers"] == ["weather", "traffic", "news"])
t("unknown product -> multiplier 1.0", A(base, product={"department": "Nope"})["multipliers"]["product"] == 1.0)
t("missing optional fields ok (model-only)", A({"Shipment_Mode": "Air", "Distance_km": 500})["delay_pct"] >= 0)
t("status ordering", e.status(0.01) == "stable" and e.status(e.thr["caution"] + 1e-6) == "caution" and e.status(0.99) == "critical")
wi = e.whatif(base, {"Shipment_Mode": "Air"}); t("what-if Surface->Air lowers risk (deadline fixed)", wi["delta_pp"] < 0, wi)
t("what-if longer scheduled days lowers risk", e.whatif(base, {"scheduled_days": 8})["delta_pp"] < 0)
t("what-if leave festival window lowers risk", e.whatif(base, {"departure_time": "2026-12-10T09:00:00"})["delta_pp"] < 0)
t("what-if no-op == baseline", abs(e.whatif(base, {})["delta_pp"]) < 1e-6)
sd = lambda h: e.lead_time({"Shipment_Mode": "Same Day", "departure_time": f"2026-11-05T{h:02d}:30:00"})["p_late"]; t("Same Day noon cutoff", sd(9) == 0.0 and sd(14) == 1.0)
lt = e.lead_time({"Shipment_Mode": "Surface"})["p_late_by_scheduled_days"]; v = [lt[str(k)] for k in range(7)]; t("P(late) non-increasing in scheduled days", all(np.diff(v) <= 1e-9), v)
t("lead_time recommends days for 95% on-time", e.lead_time({"Shipment_Mode": "Surface"})["scheduled_days_for_on_time_target"]["0.95"] in range(2, 8))
for lab, k in (("assess (no SHAP)", dict(with_shap=False)), ("assess (+SHAP top5)", dict(with_shap=True))):
    ts = []
    for _ in range(30): s = time.perf_counter(); e.assess(base, weather_points=w(63), traffic={"ratio": 1.3}, **k); ts.append((time.perf_counter() - s) * 1000)
    print(f"LATENCY {lab}: p50={np.median(ts):.1f} ms, p95={np.percentile(ts, 95):.1f} ms"); LAT[lab] = {"p50_ms": round(float(np.median(ts)), 1), "p95_ms": round(float(np.percentile(ts, 95)), 1)}
import json; json.dump({"latency": LAT, "tests_passed": int(sum(F)), "tests_total": len(F)}, open(ML_DIR / "models" / "engine_tests.json", "w"))
print(f"\n{sum(F)}/{len(F)} passed"); sys.exit(0 if all(F) else 1)
