"""Builds models/context_config.json: DATA-DERIVED weather + traffic adjustment values (not guessed).
Weather odds multipliers  <- Delivery_Logistics.csv (delay rate by weather).
Traffic slowdown factors  <- zomato_delivery_operations.csv (time-taken by traffic density / weather).
Both are rule-based at runtime and labelled as such in the UI. Damping/exposure values are ASSUMPTIONS."""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np, pandas as pd

WMO_TO_CLASS = {  # Open-Meteo weather_code -> class
    **{c: "clear" for c in (0, 1)}, **{c: "cloudy" for c in (2, 3)}, **{c: "fog" for c in (45, 48)},
    **{c: "drizzle" for c in (51, 53, 55, 56, 57)}, **{c: "rain" for c in (61, 63, 65, 66, 67, 80, 81, 82)},
    **{c: "storm" for c in (71, 73, 75, 77, 85, 86, 95, 96, 99)}}


def _odds(p): return p / (1 - p)


def build(data_dir: Path, out: Path) -> dict:
    dl = pd.read_csv(data_dir / "Delivery_Logistics.csv", usecols=["weather_condition", "delayed"])
    rate = dl.assign(y=(dl.delayed == "yes")).groupby("weather_condition").y.mean()
    n = dl.weather_condition.value_counts()
    base = rate["clear"]
    w_or = {k: round(float(_odds(rate[k]) / _odds(base)), 3) for k in ("clear", "foggy", "rainy", "stormy")}
    w_mult = {"clear": 1.0, "cloudy": 1.0, "fog": w_or["foggy"], "rain": w_or["rainy"], "storm": w_or["stormy"]}
    w_mult["drizzle"] = round(1 + (w_mult["rain"] - 1) * 0.5, 3)

    z = pd.read_csv(data_dir / "zomato_delivery_operations.csv")
    z.columns = [c.strip() for c in z.columns]
    t = z.groupby(z.Road_traffic_density.str.strip())["Time_taken (min)"].mean()
    slow = {"NORMAL": 1.0, "SLOW": round(float((t["Medium"] + t["High"]) / 2 / t["Low"]), 3),
            "TRAFFIC_JAM": round(float(t["Jam"] / t["Low"]), 3)}
    tw = z.groupby(z.Weather_conditions.str.strip())["Time_taken (min)"].mean()

    cfg = {
        "version": "2026-11-30",
        "method": "final_odds = base_odds x weather_mult x traffic_mult x news_mult (capped); contributions shown separately",
        "weather": {
            "source": f"Delivery_Logistics.csv (n={len(dl)}): delay rate clear={rate['clear']:.3f}, foggy={rate['foggy']:.3f}, "
                      f"rainy={rate['rainy']:.3f}, stormy={rate['stormy']:.3f}; hot/cold ~ clear so no temperature effect applied",
            "wmo_to_class": {str(k): v for k, v in WMO_TO_CLASS.items()},
            "class_odds_multiplier": w_mult,
            "rain_heavy_mm_per_h": 10.0, "gust_storm_kmh": 60.0,
            "route_aggregation": {"worst_point_weight": 0.6, "mean_weight": 0.4},
            "damping_on_log_odds": 0.5,
            "damping_note": "ASSUMPTION: courier last-mile data over-states freight sensitivity; halve the log-odds effect. Tune on real data.",
            "zomato_time_cross_check_min": {k: round(float(v), 2) for k, v in tw.items()}},
        "traffic": {
            "source": f"zomato_delivery_operations.csv (n={len(z)}): mean minutes Low={t['Low']:.1f} Medium={t['Medium']:.1f} "
                      f"High={t['High']:.1f} Jam={t['Jam']:.1f}",
            "speed_category_slowdown": slow,
            "exposure_share": 0.35,
            "exposure_note": "ASSUMPTION: share of end-to-end transit exposed to road congestion (rest is hub dwell / line-haul).",
            "ratio_input": "Routes API duration / staticDuration (traffic ratio) OR speedReadingIntervals share-weighted slowdown",
            "ratio_cap": 2.5},
        "news": {"severity_odds_multiplier": {"none": 1.0, "low": 1.1, "medium": 1.25, "high": 1.5},
                 "source": "EXPERT PRIOR, not learned from data. Labelled as such in UI."},
        "max_total_multiplier": 4.0}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(cfg, indent=2))
    return cfg


if __name__ == "__main__":
    ml_dir = Path(__file__).resolve().parent
    d = Path(sys.argv[1] if len(sys.argv) > 1 else ml_dir.parents[2] / "data")
    c = build(d, Path(sys.argv[2] if len(sys.argv) > 2 else ml_dir / "models" / "context_config.json"))
    print(json.dumps({"weather": c["weather"]["class_odds_multiplier"], "traffic": c["traffic"]["speed_category_slowdown"]}, indent=1))
