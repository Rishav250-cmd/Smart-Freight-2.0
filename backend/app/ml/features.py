"""Single source of truth for features. Used by train.py AND predict.py (no train/serve skew).
LEAKAGE: Transit_Time_Hours, Actual_Delivery_Days, Rating_Stars, Review_Text are only known AFTER delivery,
Order_ID/pincodes are identifiers. None of them may enter the model."""
from __future__ import annotations
import numpy as np, pandas as pd
from .festival import festival_for

FESTIVALS = ["None", "Diwali Peak", "Durga Puja / Dussehra", "Eid-ul-Fitr", "Holi",
             "Independence Day Sale", "New Year Carnival"]
PARTNERS = ["Blue Dart", "Delhivery", "Ecom Express", "Ekart", "Shadowfax", "XpressBees"]
CITIES = ["Ahmedabad", "Bengaluru", "Chennai", "Delhi_NCR", "Guwahati", "Hyderabad",
          "Kolkata", "Mumbai", "Pune", "Srinagar"]
ZONES = ["Zone A (Intra-City)", "Zone B (Within State/Region)", "Zone C (Metro-to-Metro)",
         "Zone D (Rest of India)", "Zone E (NE / J&K / Special)"]
SLA_HOURS = {"Surface": 144.0, "Air": 72.0}  # promised deadline implied by mode (verified in data)

CANDIDATES = ["is_air", "Distance_km", "is_festival", "festival_type", "Weight_kg",
              "partner", "origin", "dest", "zone"]
# Total_Shipping_Cost deliberately NOT a candidate: it is a near-exact function of mode+distance+weight (R2~0.999),
# so it only proxies them, is not a user input, and would break mode/distance what-ifs.
MONOTONE = {"is_air": 1, "Distance_km": 1, "is_festival": 1}          # delay-risk direction
MONOTONE_TIME = {"is_air": -1, "Distance_km": 1, "is_festival": 1}    # transit-hours direction
LABELS = {"is_air": "Shipping mode (Air = tighter 3-day promise)", "Distance_km": "Route distance (km)",
          "is_festival": "Festival peak season", "festival_type": "Festival type",
          "Weight_kg": "Parcel weight (kg)", "partner": "Delivery partner", "origin": "Origin city",
          "dest": "Destination city", "zone": "Logistics zone"}
RAW_COLS = ["Shipment_Mode", "Distance_km", "Festival_Peak", "Weight_kg", "Delivery_Partner",
            "Origin_City", "Destination_City", "Logistics_Zone", "Total_Shipping_Cost"]


def _code(s: pd.Series, cats: list) -> pd.Series:
    return s.map({c: i for i, c in enumerate(cats)}).astype("float32")  # unknown -> NaN (XGB missing)


def sla_hours(mode) -> np.ndarray:
    return np.where(pd.Series(mode).astype(str).values == "Air", SLA_HOURS["Air"], SLA_HOURS["Surface"])


def build(df: pd.DataFrame) -> pd.DataFrame:
    fest = df["Festival_Peak"].fillna("None") if "Festival_Peak" in df else pd.Series("None", index=df.index)
    g = lambda c: df[c] if c in df else pd.Series(np.nan, index=df.index)
    X = pd.DataFrame(index=df.index)
    X["is_air"] = (df["Shipment_Mode"] == "Air").astype("float32")
    X["Distance_km"] = g("Distance_km").astype("float32")
    X["is_festival"] = (fest != "None").astype("float32")
    X["festival_type"] = _code(fest, FESTIVALS)
    X["Weight_kg"] = g("Weight_kg").astype("float32")
    X["partner"] = _code(g("Delivery_Partner"), PARTNERS)
    X["origin"] = _code(g("Origin_City"), CITIES)
    X["dest"] = _code(g("Destination_City"), CITIES)
    X["zone"] = _code(g("Logistics_Zone"), ZONES)
    return X[CANDIDATES]


def record_to_frame(rec: dict) -> pd.DataFrame:
    """One API record -> raw frame. 'departure_time' (ISO) derives the festival if not given."""
    r = dict(rec)
    if r.get("Festival_Peak") is None:
        r["Festival_Peak"] = festival_for(r["departure_time"]) if r.get("departure_time") else "None"
    return pd.DataFrame([{c: r.get(c, np.nan) for c in RAW_COLS}])
