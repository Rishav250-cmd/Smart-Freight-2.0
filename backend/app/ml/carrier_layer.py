"""Stretch #12: carrier reliability layer on SYNTHETIC data (always labelled simulated).
Why synthetic: in the real India data the delivery partner carries no signal (observed on-time rates are flat, shown below),
so any partner ranking from it would be noise. The simulation lets the UI/recommend flow be demoed honestly.
Usage: python carrier_layer.py ../data/india_multi_agency_edd_dataset.csv   -> analytics/carrier_reliability.json"""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
from . import features as FE

SEED = 2026


def build(india_csv, out: Path):
    d = pd.read_csv(india_csv, usecols=["Delivery_Partner", "Destination_City", "Is_Delayed_SLA", "Shipment_Mode"])
    observed = d.groupby("Delivery_Partner").Is_Delayed_SLA.agg(["mean", "size"]).reset_index()
    base_on_time = 1 - float(d.Is_Delayed_SLA.mean()); rs = np.random.RandomState(SEED)
    q = {p: rs.normal(0, 0.012) for p in FE.PARTNERS}                       # simulated overall carrier quality
    rows = []
    for p in FE.PARTNERS:
        for c in FE.CITIES:
            lane = rs.normal(0, 0.02)                                       # simulated lane strength
            rows.append({"carrier": p, "destination": c, "on_time_rate": round(float(np.clip(base_on_time + q[p] + lane, 0.80, 0.995)), 4),
                         "n_simulated_shipments": int(rs.randint(150, 900))})
    j = {"is_simulation": True, "label": "SIMULATED carrier reliability - not real carrier data", "seed": SEED,
         "method": "mean anchored to observed overall on-time rate; carrier effect N(0,1.2pp) + lane effect N(0,2pp), clipped to [80%, 99.5%]",
         "observed_partner_delay_rate_real_data": [{"carrier": r.Delivery_Partner, "delay_rate": round(float(r["mean"]), 4), "n": int(r["size"])} for _, r in observed.iterrows()],
         "observed_note": "real partner delay rates are ~flat -> partner has no signal in this dataset; do not use for risk scoring",
         "rows": rows}
    out.parent.mkdir(exist_ok=True, parents=True); out.write_text(json.dumps(j)); return j


def rank_carriers(j, destination, top=3):
    r = sorted([x for x in j["rows"] if x["destination"] == destination], key=lambda x: -x["on_time_rate"])[:top]
    return {"is_simulation": True, "destination": destination, "ranked": r}


if __name__ == "__main__":
    ml_dir = Path(__file__).resolve().parent
    j = build(sys.argv[1] if len(sys.argv) > 1 else str(ml_dir.parents[2] / "data" / "india_multi_agency_edd_dataset.csv"), ml_dir / "analytics" / "carrier_reliability.json")
    print(json.dumps(j["observed_partner_delay_rate_real_data"])); print(rank_carriers(j, "Mumbai"))
