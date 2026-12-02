#!/usr/bin/env python
"""Writes RESULTS.md (our own results + limitations) and JUDGE_QA.md from the JSON artifacts, so no number can drift from the models.
Run AFTER train.py, dataco.py, carrier_layer.py, qa_check.py, test_engine.py."""
import json
from pathlib import Path
import pandas as pd

ml_dir = Path(__file__).resolve().parent
m, an = ml_dir / "models", ml_dir / "analytics"; L = lambda p: json.loads(Path(p).read_text())
M, DM, I, QA, ET = L(m / "metrics.json"), L(m / "dataco_metrics.json"), L(an / "impact.json"), L(m / "qa_report.json"), L(m / "engine_tests.json")
cfg, S, ts = L(m / "context_config.json"), L(m / "feature_schema.json"), pd.read_csv(m / "test_scores.csv")
c, d, ci, st, ab, ed = M["classifier_calibrated"], M["transit_distribution_model"], M["bootstrap_95ci"], M["status_thresholds"], M["ablation_on_test"], M["expected_delay_hours_when_late"]
mode_rate = ts.groupby("Shipment_Mode").y_true.mean(); fest_rate = ts.groupby(ts.Festival_Peak.notna()).y_true.mean()
pct = lambda x, n=1: f"{100 * x:.{n}f}%"; f3 = lambda x: f"{x:.3f}"
W = cfg["weather"]["class_odds_multiplier"]; TR = cfg["traffic"]["speed_category_slowdown"]
ab_rows = "\n".join(f"| {k} | {f3(v['roc_auc'])} | {f3(v['pr_auc'])} | {v['logloss']:.4f} |" for k, v in ab.items())
dt, dp = DM["test"], DM["product_effects"]
carrier_flat = L(an / "carrier_reliability.json")["observed_partner_delay_rate_real_data"]; cr = [x["delay_rate"] for x in carrier_flat]

R = f"""# SmartFreight: our own results and limitations (Saksham)
Every number below is generated from `models/*.json` by `make_results.py`. None is carried over from the earlier report.

## 1. Data and splits
| Dataset | Rows used | Dropped | Split |
|---|---|---|---|
| India multi-agency (primary) | {M['dev_rows'] + M['test_rows']:,} | 0 | {M['split']}; test = {M['test_rows']:,} |
| DataCo (product + timestamp layer) | {DM['rows']['used_for_learning']:,} ({DM['rows']['orders_total']:,} orders) | {DM['rows']['dropped']} | whole orders only: dev {DM['rows']['orders_dev']:,} orders / test {DM['rows']['orders_test']:,} orders, overlap {DM['rows']['order_overlap_dev_test']} |

Delay rate (India test): {pct(M['delay_rate_test'], 2)}. Label rule verified: `Is_Delayed_SLA == (Transit_Time_Hours > deadline)`, deadline 72h Air / 144h Surface.

## 2. Headline model (calibrated XGBoost, features: {', '.join(M['features'])})
| Metric | Value |
|---|---|
| ROC-AUC | {f3(c['roc_auc'])} (95% CI {f3(ci['roc_auc'][0])} to {f3(ci['roc_auc'][1])}) |
| PR-AUC (base rate {pct(M['delay_rate_test'], 1)}) | {f3(c['pr_auc'])} (95% CI {f3(ci['pr_auc'][0])} to {f3(ci['pr_auc'][1])}) |
| Log-loss / Brier / ECE | {c['logloss']:.4f} / {c['brier']:.4f} / {c['ece']:.4f} |
| Calibrator chosen by CV | {M['calibration']['chosen']} (raw XGBoost already calibrated) |
| Tuning | Optuna, 3-fold CV, monotone constraints; {M['n_estimators']['classifier']} trees; train time {M['train_seconds']} s on 1 CPU |

### Baseline vs full model (test set)
| Features | ROC-AUC | PR-AUC | Log-loss |
|---|---|---|---|
{ab_rows}

Reading: shipping mode alone is a weak baseline; distance and the festival flag carry nearly all the signal. Nothing else in the data adds anything (forward selection with a 3-fold must-win rule rejected weight, partner, cities, zone).

## 3. Operating points (chosen on out-of-fold data, reported on test)
- Critical threshold {pct(st['critical'], 0)}: precision {pct(st['test_precision_at_critical'], 0)}, recall {pct(st['test_recall_at_critical'], 0)}.
- Caution threshold {pct(st['caution'], 0)}: recall {pct(st['test_recall_at_caution'], 0)}, flags {pct(st['test_share_flagged_caution'], 1)} of shipments.

## 4. Second model: transit-time distribution
Predicts transit hours with a noise estimate, so P(late) = P(T > deadline) works for any mode, deadline or shift. Test AUC {f3(d['roc_auc'])}, log-loss {d['logloss']:.4f}. Powers what-if, custom scheduled days, traffic and the impact simulation.
Expected delay when late: MAE {ed['mae_model']:.1f} h vs {ed['mae_naive_mode_mean']:.1f} h for a per-mode average. **No gain over the average**; shown as approximate and only when P(late) >= 1%.

## 5. DataCo product + timestamp layer
- Only order hour and shipping mode carry signal. Standard/Second Class real days are about uniform over 2 to 6, First Class is always 2, Same Day is 0 days before {DM['same_day_cutoff_hour']}:00 and 1 day after.
- Product ({dp['product']['groups']}), category ({dp['category']['groups']}), department ({dp['department']['groups']}): {dp['product']['significant_after_BH_0.05'] + dp['category']['significant_after_BH_0.05'] + dp['department']['significant_after_BH_0.05']} significant after multiple-testing correction (cluster-robust by order, BH-FDR 5%); between-group variance {dp['product']['tau2_between_group_variance']:.1f}. Multipliers shrink to 1.0.
- Lookup table vs XGBoost vs physical lateness: AUC {f3(dt['table_mode_hour']['auc_vs_physical_late'])} vs {f3(dt['xgb_selected']['auc_vs_physical_late'])}, log-loss {dt['table_mode_hour']['logloss_vs_physical_late']:.4f} vs {dt['xgb_selected']['logloss_vs_physical_late']:.4f}. Mode-only baseline AUC {f3(dt['baseline_mode_only']['auc_vs_physical_late'])}.
- Label noise: {DM['checks']['canceled_rows']:,} canceled orders are always labelled on-time ({pct(DM['checks']['canceled_rows_official_label_late_rate'], 0)} late) although {pct(DM['checks']['canceled_rows_physically_late_rate'], 0)} were physically late. All label mismatches are canceled orders. We learn from the physical target.

## 6. Context layer (rule-based, shown separately in the breakdown)
| Layer | Source | Values |
|---|---|---|
| Weather | Delivery_Logistics delay rates by weather | odds x{W['fog']:.2f} fog, x{W['rain']:.2f} rain, x{W['storm']:.2f} storm; log-odds damped by {cfg['weather']['damping_on_log_odds']} (assumption) |
| Traffic | Zomato time-taken by traffic density | slowdown SLOW x{TR['SLOW']:.2f}, JAM x{TR['TRAFFIC_JAM']:.2f}; exposure share {cfg['traffic']['exposure_share']} (assumption) |
| News | expert prior, not learned | x1.1 / x1.25 / x1.5 |
| Product | DataCo, learned | x1.0 (no significant effect) |
Total multiplier capped at {cfg['max_total_multiplier']}.

## 7. Business impact (SIMULATION, labelled in the UI)
Flagged at the critical threshold: {I['n_flagged']:,} of {I['n_test']:,}; only {I['n_upgraded']} are Surface and upgradable. Upgrading them to Air with the original deadline avoids {I['breaches_avoided']} expected breaches; at INR {I['assumed_penalty_per_breach']:,.0f} per breach (assumed) the net is INR {I['net_saving_inr']:,}. Better lever in this data: extend the promise by 24h on flagged Air shipments, avoiding about {I['lever_extend_deadline_24h_for_air']['breaches_avoided']} expected breaches.

## 8. Quality assurance
- `qa_check.py`: {QA['n_checks'] - QA['n_fail']}/{QA['n_checks']} checks pass (dashboard numbers recomputed independently, contract keys preserved, artifact integrity, row counts).
- Leakage canary: adding Transit_Time_Hours gives AUC {QA['canary_auc_with_leak']:.3f}. Shuffled-label null: AUC {QA['canary_auc_shuffled']:.3f}.
- `test_engine.py`: {ET['tests_passed']}/{ET['tests_total']} behavioural tests pass. Latency p50 {ET['latency']['assess (+SHAP top5)']['p50_ms']} ms per assessment including SHAP.

## 9. Limitations (state openly)
1. **Synthetic data.** In the India set, delays occur only in festival season ({pct(fest_rate.get(True, 0), 1)} late vs {pct(fest_rate.get(False, 0), 1)} otherwise). City, zone, partner and weight carry no signal. Real partner delay rates are flat ({pct(min(cr), 2)} to {pct(max(cr), 2)}).
2. **Distance inconsistent with city pairs** in the training data, so the lane heatmap is flat by construction. `risk_surface.json` shows the real variation (distance band x season x mode).
3. **Air looks riskier only because its promised deadline is 72h, not 144h** (test delay rate Air {pct(mode_rate.get('Air', 0), 1)}, Surface {pct(mode_rate.get('Surface', 0), 1)}). Simulations keep the customer's original deadline.
4. **Weather, traffic and news are rule-based**, not learned. Weather multipliers come from courier data with a much higher base delay rate; damping and exposure values are assumptions.
5. **Geography:** DataCo is global retail, mostly US customers; its lead-time shape and noon cutoff transfer to India as assumptions, not measured Indian values.
6. **Festival dates are approximate** (`festival.py`); the model sees only a binary flag.
7. **Currency:** training costs are INR; the penalty per breach is an assumed parameter.
8. **Historical-weather enrichment (stretch) not run here:** no internet in the build environment and the India data has no dates. `weather_enrich.py` is ready and self-tested (random weather rejected, planted effect detected); DataCo coordinates are customers, not routes.
9. **Carrier layer is simulated** and labelled so everywhere.
10. **AUC near the noise ceiling:** two different model families converge on the same score, so remaining error is mostly irreducible noise in the generated data, not a modelling gap.
"""
(ml_dir / "RESULTS.md").write_text(R)

Q = f"""# Judge Q&A sheet (numbers generated from the artifacts)

**Q1. AUC {f3(c['roc_auc'])} looks too good. Is there leakage?**
We checked. Features are mode, distance and festival flag, all known before dispatch. Transit time, delivery days, ratings and reviews are excluded. Canary: adding transit time gives AUC {QA['canary_auc_with_leak']:.3f}, which is what real leakage looks like. Shuffled labels give {QA['canary_auc_shuffled']:.3f}. A second model family (transit-time distribution) lands at {f3(d['roc_auc'])}, so the ceiling is the data's noise. Shipping mode alone gives {f3(ab['baseline: shipping mode only']['roc_auc'])}.

**Q2. Then isn't the data just easy?**
Yes, and we say so. In this synthetic set, delays occur only in festival season, and mostly on Air or long Surface routes. We do not claim the extra features help beyond that.

**Q3. Why does Air show higher risk than Surface?**
Air's promised deadline is 72h versus 144h for Surface; scheduled days follow mode one to one in both datasets. In what-if and impact simulations the customer's original deadline is kept, so upgrading to Air lowers risk.

**Q4. Is the weather and traffic effect learned?**
No. Neither training set has weather or traffic. It is a transparent, rule-based odds adjustment shown as a separate bar. Weather values come from observed delay rates in a courier dataset (x{W['rain']:.1f} rain, x{W['storm']:.1f} storm), traffic slowdowns from observed delivery times (x{TR['TRAFFIC_JAM']:.2f} in a jam), news from an expert prior. Damping and exposure are assumptions and labelled so.

**Q5. The training data is not India route data. Why trust it?**
Primary data is Indian (INR, Indian cities, festivals) but synthetic. DataCo is global retail. We use DataCo only for lead-time shape, the Same Day noon cutoff and a product test, and state that it transfers as an assumption.

**Q6. Why do product, category and department not matter?**
We tested {dp['product']['groups']} + {dp['category']['groups']} + {dp['department']['groups']} groups with a cluster-robust test by order and 5% false-discovery control: none significant. Real delivery days in DataCo are about uniform within a mode. We report the layer, show it contributes 0, and do not invent an effect.

**Q7. Why did you not use the official `Late_delivery_risk` label?**
All {DM['checks']['canceled_rows']:,} canceled orders carry label 0 even though {pct(DM['checks']['canceled_rows_physically_late_rate'], 0)} were physically late. We learn from real days > scheduled days instead and report the official label as secondary.

**Q8. Rows of one order share a result. Did that inflate your scores?**
It would have. We split and cross-validate by whole order (overlap {DM['rows']['order_overlap_dev_test']}). A mock-weather test caught this early: random weather looked useful until we grouped by order.

**Q9. Why two models?**
The calibrated classifier is the headline score. The transit-time model answers counterfactuals (other mode, other deadline, traffic) that a classifier trained on fixed deadlines cannot. Same accuracy ({f3(c['roc_auc'])} vs {f3(d['roc_auc'])}).

**Q10. Is {pct(c['ece'], 1)} calibration error real?**
Quantile-bin ECE on the untouched test set. Platt and isotonic were tried by cross-validation and did not beat the raw output, so none is applied. See the calibration curve.

**Q11. What does the business impact number mean?**
A labelled simulation with an assumed INR {I['assumed_penalty_per_breach']:,.0f} per breach. Upgrading flagged Surface shipments is a net loss (INR {I['net_saving_inr']:,}) because few are upgradable; extending the promise on flagged Air shipments avoids more breaches. We report that rather than a flattering number.

**Q12. How is the expected delay computed?**
From the transit model, only when P(late) is at least 1%. It does not beat a per-mode average (MAE {ed['mae_model']:.1f} h vs {ed['mae_naive_mode_mean']:.1f} h), so the UI shows it as approximate.

**Q13. Why is the lane heatmap flat?**
City and zone have no signal; the data's distance does not follow city pairs. We show the flat map honestly and add `risk_surface.json` where risk actually varies.

**Q14. What if Google, weather or news fails?**
Pass no context and the engine returns the model-only score. The breakdown shows zero for missing layers.

**Q15. Is the carrier reliability real?**
No. It is simulated and labelled. Real partner delay rates are flat ({pct(min(cr), 2)} to {pct(max(cr), 2)}), so a real ranking would be noise.

**Q16. Is it fast enough for a live site?**
p50 {ET['latency']['assess (+SHAP top5)']['p50_ms']} ms per assessment including SHAP, on one CPU.

**Q17. What would you do with more time?**
Real route-level data with dates and coordinates, then run the prepared historical-weather enrichment; validate the weather and traffic multipliers against real India outcomes; real carrier data.
"""
(ml_dir / "JUDGE_QA.md").write_text(Q); print("written", len(R), len(Q))
