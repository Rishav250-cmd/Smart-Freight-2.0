import pandas as pd
import numpy as np
import requests
import json
from datetime import datetime, timezone
from pathlib import Path

np.random.seed(42)

DATA_DIR = Path(__file__).resolve().parent


def read_source(filename):
    candidates = (DATA_DIR / filename, DATA_DIR.parent / filename)
    source = next((path for path in candidates if path.is_file()), None)
    if source is None:
        expected = " or ".join(str(path) for path in candidates)
        raise FileNotFoundError(f"Required input file '{filename}' not found at {expected}")
    return pd.read_csv(source, low_memory=False)

# ============================================================
# 0. Column mapping — adjust to your actual CSV headers
# ============================================================
EDD_MAP = {
    "shipment_id": ["Shipment_ID", "shipment_id", "Order_ID"],
    "carrier": ["Carrier", "carrier", "Delivery_Partner"],
    "origin_city": ["Origin_City", "origin_city"],
    "destination_city": ["Destination_City", "destination_city"],
    "origin_pincode": ["Origin_Pincode", "origin_pincode"],
    "destination_pincode": ["Destination_Pincode", "destination_pincode"],
    "zone": ["Zone", "zone", "Logistics_Zone"],
    "distance_km": ["Road_Distance_km", "Distance_km"],
    "shipping_mode": ["Shipping_Mode", "Mode", "Shipment_Mode"],
    "dispatch_timestamp": [
        "Dispatch_Timestamp", "Dispatch_Date", "Order_Date", "Booking_Date", "Shipment_Date"
    ],
    "scheduled_delivery_days": ["SLA_Days", "Scheduled_Days"],
    "is_delayed": ["Is_Delayed_SLA", "is_delayed"],
    "transit_time_hours": ["Transit_Time_Hours", "transit_time_hours"],
}

DL_MAP = {
    "vehicle_type": ["vehicle_type", "Vehicle_Type"],
    "weather_condition": ["weather_condition", "Weather_Condition"],
}

ZOMATO_MAP = {
    "traffic_density": ["traffic_density", "Traffic_Density", "Road_traffic_density"],
    "city": ["City", "city", "Delivery_person_City"],
}

def resolve(df, mapping, label):
    out, missing = {}, []
    for t, candidates in mapping.items():
        found = next((c for c in candidates if c in df.columns), None)
        if found is None: missing.append(f"{t} (tried {candidates})")
        else: out[t] = found
    if missing:
        raise KeyError(f"[{label}] Missing columns:\n  - " + "\n  - ".join(missing))
    return out

# ============================================================
# 1. Load and basic cleaning
# ============================================================
edd_raw = read_source("india_multi_agency_edd_dataset.csv")
dl_raw  = read_source("Delivery_Logistics.csv")
zomato  = read_source("zomato_delivery_operations.csv")

edd_cols = resolve(edd_raw, EDD_MAP, "EDD")
dl_cols  = resolve(dl_raw, DL_MAP, "DeliveryLogistics")
z_cols   = resolve(zomato, ZOMATO_MAP, "Zomato")

edd = edd_raw.rename(columns={v:k for k,v in edd_cols.items()})[list(edd_cols.keys())].copy()

for c in ["distance_km","scheduled_delivery_days","transit_time_hours","is_delayed"]:
    edd[c] = pd.to_numeric(edd[c], errors="coerce")
edd["dispatch_timestamp"] = pd.to_datetime(edd["dispatch_timestamp"], errors="coerce", utc=True).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)

for c in ["carrier","origin_city","destination_city","shipping_mode","zone"]:
    edd[c] = edd[c].astype(str).str.strip().str.title().replace({"Nan": np.nan})

# ============================================================
# 2. Drop unrecoverable rows (counted, not silent)
# ============================================================
drop_log = {}
def drop(df, mask, reason):
    n = int(mask.sum())
    if n: drop_log[reason] = drop_log.get(reason,0)+n
    return df[~mask].copy()

before = len(edd)
edd = edd.drop_duplicates(subset="shipment_id")
drop_log["duplicate_id"] = before - len(edd)

required = ["shipment_id","carrier","origin_city","destination_city",
            "distance_km","shipping_mode","dispatch_timestamp",
            "scheduled_delivery_days","is_delayed","transit_time_hours"]
edd = drop(edd, edd[required].isna().any(axis=1), "null_required")
edd = drop(edd, ~edd["is_delayed"].isin([0,1]), "invalid_target")
edd = drop(edd, edd["transit_time_hours"]<0, "negative_transit")
edd = drop(edd, edd["distance_km"]<=0, "non_positive_distance")

# Domain clipping + flags (not dropped)
edd["flag_distance_clip"] = (~edd["distance_km"].between(0.5,5000)).astype(int)
edd["distance_km"] = edd["distance_km"].clip(0.5,5000)
edd["flag_sla_clip"] = (~edd["scheduled_delivery_days"].between(1,30)).astype(int)
edd["scheduled_delivery_days"] = edd["scheduled_delivery_days"].clip(1,30)

# ============================================================
# 3. Supplement vehicle_type and weather_condition from Delivery Logistics
# ============================================================
dl = dl_raw.rename(columns={v:k for k,v in dl_cols.items()})[list(dl_cols.keys())].copy()
for c in dl.columns:
    dl[c] = dl[c].astype(str).str.strip().str.title().replace({"Nan": np.nan})
dl = dl.dropna().drop_duplicates()
allowed_weather = {"Clear","Rainy","Foggy","Stormy","Hot","Cold"}
dl = dl[dl["weather_condition"].isin(allowed_weather)]

dl_sample = dl.sample(n=len(edd), replace=True, random_state=42).reset_index(drop=True)
edd["vehicle_type"] = dl_sample["vehicle_type"].values
edd["weather_condition_dl"] = dl_sample["weather_condition"].values

# ============================================================
# 4. Inject traffic density proxy from Zomato
# ============================================================
zomato = zomato.rename(columns={v:k for k,v in z_cols.items()})[list(z_cols.keys())].copy()
zomato["traffic_density"] = zomato["traffic_density"].astype(str).str.strip().str.title()
density_map = {"Low":1.0, "Medium":1.2, "High":1.5, "Jam":1.8}
zomato["traffic_ratio_proxy"] = zomato["traffic_density"].map(density_map)
zomato = zomato.dropna(subset=["traffic_ratio_proxy"])

z_sample = zomato.sample(n=len(edd), replace=True, random_state=42).reset_index(drop=True)
edd["traffic_ratio"] = z_sample["traffic_ratio_proxy"].values
edd["traffic_source"] = "zomato_traffic_density_proxy"

# ============================================================
# 5. Open-Meteo real historical weather (with fallback)
# ============================================================
CITY_COORD = {
    # Approximate city-center coordinates for historical weather lookup.
    "Delhi": (28.6139, 77.2090), "Mumbai": (19.0760, 72.8777),
    "Bengaluru": (12.9716, 77.5946), "Chennai": (13.0827, 80.2707),
    "Kolkata": (22.5726, 88.3639), "Hyderabad": (17.3850, 78.4867),
    "Pune": (18.5204, 73.8567), "Ahmedabad": (23.0225, 72.5714),
    "Delhi_Ncr": (28.6139, 77.2090),
    "Srinagar": (34.0837, 74.7973),
    "Guwahati": (26.1445, 91.7362),
}

def fetch_weather(lat, lon, date_str):
    try:
        r = requests.get("https://archive-api.open-meteo.com/v1/archive", params={
            "latitude": lat, "longitude": lon,
            "start_date": date_str, "end_date": date_str,
            "daily": "temperature_2m_max,precipitation_sum,weather_code",
            "timezone": "Asia/Kolkata",
        }, timeout=15)
        if r.status_code == 200:
            d = r.json().get("daily", {})
            return {"precip_mm": (d.get("precipitation_sum") or [None])[0],
                    "weather_code": (d.get("weather_code") or [None])[0]}
    except requests.RequestException:
        pass
    return {"precip_mm": None, "weather_code": None}

weather_rows = []
weather_cache = {}
for _, r in edd.iterrows():
    coord = CITY_COORD.get(r["origin_city"])
    if coord and pd.notna(r["dispatch_timestamp"]):
        date_str = r["dispatch_timestamp"].strftime("%Y-%m-%d")
        cache_key = (*coord, date_str)
        if cache_key not in weather_cache:
            weather_cache[cache_key] = fetch_weather(*coord, date_str)
        weather_rows.append(weather_cache[cache_key])
    else:
        weather_rows.append({"precip_mm": None, "weather_code": None})

weather_df = pd.DataFrame(weather_rows)
edd = pd.concat([edd.reset_index(drop=True), weather_df], axis=1)

def severity_from_weather(precip, code):
    if pd.isna(code): return np.nan
    precip = 0 if pd.isna(precip) else precip
    if precip > 20 or code in (65,67,82,95,96,99): return 0.8
    if precip > 5  or code in (61,63,80,81):         return 0.5
    if precip > 0  or code in (51,53,55):            return 0.3
    return 0.0

edd["weather_severity"] = [severity_from_weather(p,c) for p,c in zip(edd["precip_mm"], edd["weather_code"])]

DL_SEVERITY = {"Clear":0.0,"Hot":0.1,"Cold":0.15,"Rainy":0.4,"Foggy":0.5,"Stormy":0.8}
mask_missing = edd["weather_severity"].isna()
edd.loc[mask_missing, "weather_severity"] = edd.loc[mask_missing, "weather_condition_dl"].map(DL_SEVERITY)
edd["weather_severity"] = edd["weather_severity"].fillna(0.0)

edd["weather_source"] = np.where(~mask_missing, "open-meteo",
                                  np.where(edd["weather_severity"]>0, "dl_label_fallback", "fallback_zero"))

# ============================================================
# 6. Final schema, leakage removal, validation
# ============================================================
LEAKAGE = ["actual_delivery_days","expected_delivery_timestamp","delay_reason","transit_time_hours"]
edd = edd.drop(columns=[c for c in LEAKAGE if c in edd.columns], errors="ignore")

FINAL_COLS = [
    "shipment_id","carrier","origin_city","origin_pincode",
    "destination_city","destination_pincode","zone",
    "distance_km","shipping_mode","vehicle_type",
    "dispatch_timestamp","scheduled_delivery_days",
    "weather_condition_dl","weather_severity","weather_source",
    "traffic_ratio","traffic_source",
    "is_delayed",
    "flag_distance_clip","flag_sla_clip",
]
edd = edd[[c for c in FINAL_COLS if c in edd.columns]].copy()

def validate(df):
    errors = []
    if len(df) == 0: errors.append("empty dataframe")
    if df["shipment_id"].duplicated().any(): errors.append("duplicate shipment_id")
    if df[["shipment_id","distance_km","is_delayed"]].isna().any().any():
        errors.append("nulls in critical fields")
    if not df["is_delayed"].isin([0,1]).all(): errors.append("target not binary")
    if not df["weather_severity"].between(0,1).all(): errors.append("weather_severity out of range")
    if not df["traffic_ratio"].between(1.0,1.8).all(): errors.append("traffic_ratio out of range")
    if set(LEAKAGE) & set(df.columns): errors.append("leakage present")
    if errors:
        raise AssertionError("Validation failed:\n  - " + "\n  - ".join(errors))
    print(f"✅ Validation passed: {len(df)} rows")

validate(edd)

# ============================================================
# 7. Quality report and output
# ============================================================
report = {
    "rows": len(edd),
    "dropped": drop_log,
    "weather_source": edd["weather_source"].value_counts().to_dict(),
    "traffic_source": edd["traffic_source"].value_counts().to_dict(),
    "delay_rate": float(edd["is_delayed"].mean()),
    "carrier_dist": edd["carrier"].value_counts().head(10).to_dict(),
    "generated_at": datetime.now(timezone.utc).isoformat(),
}
with open(DATA_DIR / "smartfreight_data_quality.json","w") as f:
    json.dump(report, f, indent=2)

edd.to_csv(DATA_DIR / "smartfreight_india_integrated.csv", index=False)
edd.to_parquet(DATA_DIR / "smartfreight_india_integrated.parquet", index=False)
print(json.dumps(report, indent=2))
