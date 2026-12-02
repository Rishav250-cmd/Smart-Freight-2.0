# SmartFreight /ml (Saksham)

## Run
From the repository root:
```powershell
python -m pip install -r backend/app/ml/requirements.txt
python -m backend.app.ml.train --trials 25 --timeout 600 --jobs 4
python -m backend.app.ml.analytics
python -m backend.app.ml.dataco
```
Flags: `--skip-select` (use mode+distance+festival), `--trials`, `--timeout`, `--jobs`.
Model outputs are written to `backend/app/ml/models/`; graph JSONs go to
`backend/app/ml/analytics/`.
The final command builds the separate DataCo product and lead-time layer; it
expects the DataCo CSV in `data/`.

## Design
- **Primary risk model**: India multi-agency EDD only (210,850 rows, INR, Indian cities). The separate DataCo layer below does not feed its risk features.
- **Label check**: `Is_Delayed_SLA == (Transit_Time_Hours > deadline)`, deadline = 72h Air / 144h Surface (asserted 100%).
- **Leakage**: Transit_Time_Hours, Actual_Delivery_Days, Rating_Stars, Review_Text, Order_ID, pincodes never used as features.
  `Total_Shipping_Cost` excluded: near-exact function of mode+distance+weight (R2 0.999).
- **Selection**: forward CV selection -> `is_festival`, `is_air`, `Distance_km`. Weight, partner, cities, zone add nothing (synthetic data).
- **Model A (headline)**: XGBoost, monotone constraints, Optuna-tuned (3-fold CV), 5-fold cross-fitting, calibrator picked by CV (none/Platt/isotonic).
- **Model B (what-if)**: transit-hours model `T = mu(x) + sigma(x)*z` (2 XGB + empirical z-CDF). P(late) = P(T > deadline) for ANY mode/deadline/shift.
  Same accuracy as A (AUC 0.982). Powers /whatif, custom scheduled_days, traffic, expected delay, impact sim.
- **Context layer** (`context_config.json`): odds multipliers. Weather from Delivery_Logistics delay rates; traffic slowdown from Zomato time-taken;
  news = expert prior. Damping/exposure = assumptions. Rule-based; UI must say so.
- **DataCo layer** (`dataco.py`): product/category/department lead-time tables, Same Day cutoff, and optional product odds multipliers. DataCo is global retail data; these are transfer assumptions, not Indian measurements.

## Hand-off (Rishav)
```python
from backend.app.ml.predict import Engine
e = Engine("backend/app/ml/models")
rec = {"Shipment_Mode": "Surface", "Distance_km": 2100, "departure_time": "2026-11-05T09:00:00"}
e.assess(rec, weather_points=[{"weather_code": 65, "precipitation_mm": 3}],        # Open-Meteo per point
         traffic={"ratio": 1.2} or {"speed_intervals": [{"category": "SLOW", "distance_m": 2e5}]},  # Routes API
         news={"severity": "low"}, scheduled_days=None)
e.whatif(rec, {"Shipment_Mode": "Air"})   # or {"scheduled_days": 8} / {"departure_time": ...}
e.cost_estimate("Air", km, kg)            # for /recommend
e.lead_time(rec, product={"department": "Fan Shop"}, scheduled_days=4)
```
`festival.py` maps departure date -> festival. **Dates are approximate: verify.** Weather points use Open-Meteo weather codes, with `precipitation_mm` and `wind_gusts_kmh` after unit conversion.
Fallback: pass no weather/traffic/news -> model-only score.

This engine is not yet connected to the current FastAPI `/assess` route. That
request uses `Standard Class`/`Second Class`/`First Class`/`Same Day`, while this
model requires `Air` or `Surface`. The fitted feature set does not use weight,
but the shipping-mode values still need an agreed mapping before live API
integration. The API's weather response also needs an adapter to provide the
weather-code and precipitation/gust fields this context layer consumes.

## Limits to say openly
1. Data is synthetic. Delays occur ONLY in festival season (0% otherwise) and mostly Air or Surface >2000 km. City/zone/partner carry no signal.
2. Distance_km in data is not consistent with city pairs (random). Use Google distance at inference; lane heatmap is flat by construction (`risk_surface.json` shows real variation).
3. Air looks riskier only because its promised deadline is 72h vs 144h. Mode upgrade keeps the customer's original deadline in simulations.
4. Weather/traffic/news layers are rule-based; weather ORs come from courier data (27% base rate), damped x0.5.
5. Expected delay when late: no better than per-mode mean (MAE 6.8h vs 6.6h). Shown as approximate, only when P(late) >= 1%.
6. Festival windows are assumptions; model sees a binary flag.
7. Impact sim: only 31 of 1,741 flagged test shipments are Surface-upgradable; net saving negative at INR 1,500/breach. Better lever: extend promised deadline +24h on flagged Air.
