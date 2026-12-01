# Judge Q&A sheet (numbers generated from the artifacts)

**Q1. AUC 0.982 looks too good. Is there leakage?**
We checked. Features are mode, distance and festival flag, all known before dispatch. Transit time, delivery days, ratings and reviews are excluded. Canary: adding transit time gives AUC 1.000, which is what real leakage looks like. Shuffled labels give 0.510. A second model family (transit-time distribution) lands at 0.982, so the ceiling is the data's noise. Shipping mode alone gives 0.786.

**Q2. Then isn't the data just easy?**
Yes, and we say so. In this synthetic set, delays occur only in festival season, and mostly on Air or long Surface routes. We do not claim the extra features help beyond that.

**Q3. Why does Air show higher risk than Surface?**
Air's promised deadline is 72h versus 144h for Surface; scheduled days follow mode one to one in both datasets. In what-if and impact simulations the customer's original deadline is kept, so upgrading to Air lowers risk.

**Q4. Is the weather and traffic effect learned?**
No. Neither training set has weather or traffic. It is a transparent, rule-based odds adjustment shown as a separate bar. Weather values come from observed delay rates in a courier dataset (x2.8 rain, x3.4 storm), traffic slowdowns from observed delivery times (x1.47 in a jam), news from an expert prior. Damping and exposure are assumptions and labelled so.

**Q5. The training data is not India route data. Why trust it?**
Primary data is Indian (INR, Indian cities, festivals) but synthetic. DataCo is global retail. We use DataCo only for lead-time shape, the Same Day noon cutoff and a product test, and state that it transfers as an assumption.

**Q6. Why do product, category and department not matter?**
We tested 118 + 50 + 11 groups with a cluster-robust test by order and 5% false-discovery control: none significant. Real delivery days in DataCo are about uniform within a mode. We report the layer, show it contributes 0, and do not invent an effect.

**Q7. Why did you not use the official `Late_delivery_risk` label?**
All 7,754 canceled orders carry label 0 even though 57% were physically late. We learn from real days > scheduled days instead and report the official label as secondary.

**Q8. Rows of one order share a result. Did that inflate your scores?**
It would have. We split and cross-validate by whole order (overlap 0). A mock-weather test caught this early: random weather looked useful until we grouped by order.

**Q9. Why two models?**
The calibrated classifier is the headline score. The transit-time model answers counterfactuals (other mode, other deadline, traffic) that a classifier trained on fixed deadlines cannot. Same accuracy (0.982 vs 0.982).

**Q10. Is 0.1% calibration error real?**
Quantile-bin ECE on the untouched test set. Platt and isotonic were tried by cross-validation and did not beat the raw output, so none is applied. See the calibration curve.

**Q11. What does the business impact number mean?**
A labelled simulation with an assumed INR 1,500 per breach. Upgrading flagged Surface shipments is a net loss (INR -86,501) because few are upgradable; extending the promise on flagged Air shipments avoids more breaches. We report that rather than a flattering number.

**Q12. How is the expected delay computed?**
From the transit model, only when P(late) is at least 1%. It does not beat a per-mode average (MAE 6.8 h vs 6.6 h), so the UI shows it as approximate.

**Q13. Why is the lane heatmap flat?**
City and zone have no signal; the data's distance does not follow city pairs. We show the flat map honestly and add `risk_surface.json` where risk actually varies.

**Q14. What if Google, weather or news fails?**
Pass no context and the engine returns the model-only score. The breakdown shows zero for missing layers.

**Q15. Is the carrier reliability real?**
No. It is simulated and labelled. Real partner delay rates are flat (3.42% to 3.53%), so a real ranking would be noise.

**Q16. Is it fast enough for a live site?**
p50 17.6 ms per assessment including SHAP, on one CPU.

**Q17. What would you do with more time?**
Real route-level data with dates and coordinates, then run the prepared historical-weather enrichment; validate the weather and traffic multipliers against real India outcomes; real carrier data.
