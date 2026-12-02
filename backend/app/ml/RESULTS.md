# SmartFreight: our own results and limitations (Saksham)
Every number below is generated from `models/*.json` by `make_results.py`. None is carried over from the earlier report.

## 1. Data and splits
| Dataset | Rows used | Dropped | Split |
|---|---|---|---|
| India multi-agency (primary) | 210,850 | 0 | 80/20 stratified; dev uses 5-fold cross-fitting; test = 42,170 |
| DataCo (product + timestamp layer) | 180,519 (65,752 orders) | 0 | whole orders only: dev 52,601 orders / test 13,151 orders, overlap 0 |

Delay rate (India test): 3.49%. Label rule verified: `Is_Delayed_SLA == (Transit_Time_Hours > deadline)`, deadline 72h Air / 144h Surface.

## 2. Headline model (calibrated XGBoost, features: is_festival, is_air, Distance_km)
| Metric | Value |
|---|---|
| ROC-AUC | 0.982 (95% CI 0.980 to 0.983) |
| PR-AUC (base rate 3.5%) | 0.609 (95% CI 0.584 to 0.636) |
| Log-loss / Brier / ECE | 0.0587 / 0.0187 / 0.0011 |
| Calibrator chosen by CV | none (raw XGBoost already calibrated) |
| Tuning | Optuna, 3-fold CV, monotone constraints; 1071 trees; train time 228.9 s on 1 CPU |

### Baseline vs full model (test set)
| Features | ROC-AUC | PR-AUC | Log-loss |
|---|---|---|---|
| baseline: shipping mode only | 0.786 | 0.097 | 0.1269 |
| mode + distance | 0.898 | 0.178 | 0.1086 |
| mode + distance + festival | 0.982 | 0.609 | 0.0587 |
| selected | 0.982 | 0.609 | 0.0587 |

Reading: shipping mode alone is a weak baseline; distance and the festival flag carry nearly all the signal. Nothing else in the data adds anything (forward selection with a 3-fold must-win rule rejected weight, partner, cities, zone).

## 3. Operating points (chosen on out-of-fold data, reported on test)
- Critical threshold 33%: precision 56%, recall 67%.
- Caution threshold 16%: recall 89%, flags 7.2% of shipments.

## 4. Second model: transit-time distribution
Predicts transit hours with a noise estimate, so P(late) = P(T > deadline) works for any mode, deadline or shift. Test AUC 0.982, log-loss 0.0597. Powers what-if, custom scheduled days, traffic and the impact simulation.
Expected delay when late: MAE 6.8 h vs 6.6 h for a per-mode average. **No gain over the average**; shown as approximate and only when P(late) >= 1%.

## 5. DataCo product + timestamp layer
- Only order hour and shipping mode carry signal. Standard/Second Class real days are about uniform over 2 to 6, First Class is always 2, Same Day is 0 days before 12:00 and 1 day after.
- Product (118), category (50), department (11): 0 significant after multiple-testing correction (cluster-robust by order, BH-FDR 5%); between-group variance 0.0. Multipliers shrink to 1.0.
- Lookup table vs XGBoost vs physical lateness: AUC 0.775 vs 0.773, log-loss 0.4995 vs 0.5001. Mode-only baseline AUC 0.742.
- Label noise: 7,754 canceled orders are always labelled on-time (0% late) although 57% were physically late. All label mismatches are canceled orders. We learn from the physical target.

## 6. Context layer (rule-based, shown separately in the breakdown)
| Layer | Source | Values |
|---|---|---|
| Weather | Delivery_Logistics delay rates by weather | odds x2.06 fog, x2.82 rain, x3.35 storm; log-odds damped by 0.5 (assumption) |
| Traffic | Zomato time-taken by traffic density | slowdown SLOW x1.27, JAM x1.47; exposure share 0.35 (assumption) |
| News | expert prior, not learned | x1.1 / x1.25 / x1.5 |
| Product | DataCo, learned | x1.0 (no significant effect) |
Total multiplier capped at 4.0.

## 7. Business impact (SIMULATION, labelled in the UI)
Flagged at the critical threshold: 1,741 of 42,170; only 31 are Surface and upgradable. Upgrading them to Air with the original deadline avoids 12.7 expected breaches; at INR 1,500 per breach (assumed) the net is INR -86,501. Better lever in this data: extend the promise by 24h on flagged Air shipments, avoiding about 836.0 expected breaches.

## 8. Quality assurance
- `qa_check.py`: 59/59 checks pass (dashboard numbers recomputed independently, contract keys preserved, artifact integrity, row counts).
- Leakage canary: adding Transit_Time_Hours gives AUC 1.000. Shuffled-label null: AUC 0.510.
- `test_engine.py`: 24/24 behavioural tests pass. Latency p50 17.6 ms per assessment including SHAP.

## 9. Limitations (state openly)
1. **Synthetic data.** In the India set, delays occur only in festival season (11.6% late vs 0.0% otherwise). City, zone, partner and weight carry no signal. Real partner delay rates are flat (3.42% to 3.53%).
2. **Distance inconsistent with city pairs** in the training data, so the lane heatmap is flat by construction. `risk_surface.json` shows the real variation (distance band x season x mode).
3. **Air looks riskier only because its promised deadline is 72h, not 144h** (test delay rate Air 11.2%, Surface 0.9%). Simulations keep the customer's original deadline.
4. **Weather, traffic and news are rule-based**, not learned. Weather multipliers come from courier data with a much higher base delay rate; damping and exposure values are assumptions.
5. **Geography:** DataCo is global retail, mostly US customers; its lead-time shape and noon cutoff transfer to India as assumptions, not measured Indian values.
6. **Festival dates are approximate** (`festival.py`); the model sees only a binary flag.
7. **Currency:** training costs are INR; the penalty per breach is an assumed parameter.
8. **Historical-weather enrichment (stretch) not run here:** no internet in the build environment and the India data has no dates. `weather_enrich.py` is ready and self-tested (random weather rejected, planted effect detected); DataCo coordinates are customers, not routes.
9. **Carrier layer is simulated** and labelled so everywhere.
10. **AUC near the noise ceiling:** two different model families converge on the same score, so remaining error is mostly irreducible noise in the generated data, not a modelling gap.
