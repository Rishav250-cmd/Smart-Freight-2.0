# Indian Multi-Agency E-Commerce Logistics & EDD (Version 2)

## 1. Title
**Indian Multi-Agency E-Commerce Logistics and Expected Delivery Date (EDD) Prediction Dataset (Version 2)**

## 2. Source Information
* **Creators & Donors:** Santanu Samanta
* **Domain:** E-commerce supply chain logistics, multi-carrier cost optimization, operational forecasting, and natural language processing (NLP).
* **Date:** November 2026

## 3. Past Usage & Project Motivation
This dataset expands upon Version 1 by scaling instance volume to **210,850 records**, restoring financial fee structures, and introducing authentic user feedback loops. It serves as a comprehensive benchmark for:
* **Expected Delivery Date (EDD) Regression:** Predicting exact transit hours and delivery timelines.
* **Service Level Agreement (SLA) Classification:** Binary modeling of on-time vs. delayed consignments.
* **Cost-vs-Speed Optimization:** Balancing freight expenses, fuel surcharges, and transit modes across competing logistics providers.
* **NLP Sentiment Analysis:** Multi-class classification of star ratings and polarity analysis using mixed-length feedback reviews.
* **Data Imputation & Cleaning:** Managing controlled missing values (`NaNs`) across numeric and textual features.

## 4. Relevant Information & Methodology
This dataset contains **210,850 realistic e-commerce shipment records** simulated across 6 major Indian logistics carriers: **Blue Dart, Delhivery, Ekart, XpressBees, Ecom Express, and Shadowfax**.

* **Spatial Routing & Zones:** Mapped across 6-digit Indian pincodes spanning Intra-City (Zone A), Within State/Region (Zone B), Metro-to-Metro (Zone C), Rest of India (Zone D), and North-East/J&K/Special territories (Zone E).
* **Cost Modeling:** Incorporates freight calculations, warehouse handling fees, fuel surcharges, and insurance fees.
* **Seasonal Surges (`Festival_Peak`):** Features authentic Indian festive rush labels (*Durga Puja / Dussehra, Diwali Peak, Eid-ul-Fitr, Holi, Independence Day Sale, New Year Carnival*).
* **Customer Feedback & Sparsity:** Includes 1–5 star ratings and mixed-length natural review text (ranging from brief 2-word reactions to detailed multi-sentence comments). Controlled missing values (`NaNs`) have been injected (~3% in ratings, ~2% in text) to mirror real-world database noise.

## 5. Number of Instances
* **Total Records:** 210,850 rows

## 6. Number of Attributes
* **Total Columns:** 21 attributes (16 predictive features, financial parameters, and target/feedback fields)

## 7. Attribute Information

### Independent Predictive & Financial Features:
1. **Order_ID:** Unique shipment tracking identifier string (`IND2026xxxxxxxx`)[cite: 1]
2. **Delivery_Partner:** Logistics service provider name (categorical)[cite: 1]
3. **Origin_City:** Warehouse dispatch hub city in India (categorical)[cite: 1]
4. **Origin_Pincode:** 6-digit Indian origin postal code (integer)[cite: 1]
5. **Destination_City:** Customer delivery destination city (categorical)[cite: 1]
6. **Destination_Pincode:** 6-digit Indian destination postal code (integer)[cite: 1]
7. **Logistics_Zone:** Spatial routing tier from Zone A to Zone E (categorical)[cite: 1]
8. **Distance_km:** Calculated route distance between origin and destination in kilometers (float)[cite: 1]
9. **Shipment_Mode:** Transport classification: `Surface` vs. `Air` (categorical)[cite: 1]
10. **Weight_kg:** Parcel deadweight in kilograms (float)[cite: 1]
11. **Warehouse_Handling_Fee:** Base warehouse processing fee in INR (float)
12. **Fuel_Surcharge:** Dynamic fuel surcharge scaled by weight in INR (float)
13. **Freight_Cost:** Computed line-haul shipping cost in INR (float)
14. **Insurance_Fee:** Consignment insurance charge in INR (float)
15. **Total_Shipping_Cost:** Cumulative shipping cost charged by the carrier in INR (float)
16. **Festival_Peak:** Cultural holiday or festive surge category (categorical)[cite: 1]

### Target & Feedback Fields:
17. **Transit_Time_Hours:** Total delivery time in hours *(Target for EDD regression)* (float)[cite: 1]
18. **Actual_Delivery_Days:** Total transit duration expressed in fractional days (float)
19. **Is_Delayed_SLA:** Binary indicator (1 = breached promised SLA, 0 = on-time) *(Target for classification)* (integer)[cite: 1]
20. **Rating_Stars:** Customer feedback rating from 1.0 to 5.0 *(Contaminated with ~3% synthetic missing values)* (float)[cite: 1]
21. **Review_Text:** Variable-length natural language review comment string *(Contaminated with ~2% synthetic missing values)* (string)[cite: 1]

## 8. Missing Attribute Values
* **Yes.** Controlled missing values (`NaN`) are present in `Rating_Stars` (~3%) and `Review_Text` (~2%) to replicate real-world database sparsity[cite: 1]. All other logistics and cost columns are complete.

## 9. License
[CC0: Public Domain](https://creativecommons.org/publicdomain/zero/1.0/)