# SmartFreight DataCo model pipeline

This folder trains the base delivery-delay model and produces the five analytics
JSON files used by the API contracts. The model uses historical order details;
live weather and traffic adjustments remain in the backend context layer.

## Data source

`DataCoSupplyChainDataset.csv` and `DescriptionDataCoSupplyChain.csv` are stored
in the repository's root `data/` directory. The source is [Mendeley Data,
version 5](https://data.mendeley.com/datasets/8gx2fvg2k6/5), licensed CC BY 4.0. Cite Fabian
Constante, Fernando Silva, and António Pereira (2019), DOI
[10.17632/8gx2fvg2k6.5](https://doi.org/10.17632/8gx2fvg2k6.5).

The raw CSV contains personal and post-delivery fields. Keep it local. The
pipeline removes customer identifiers and post-outcome fields before feature
construction.

## Run

From the repository root:

```powershell
python -m pip install -r backend/app/ml/requirements.txt
python -m backend.app.ml.run_pipeline
```

To run the standalone cleaner and export the feature-engineered dataset:

```powershell
python -m backend.app.ml.data_cleaning
```

This writes `data/dataco_feature_engineered.parquet` and cleaning/seasonality
reports under `backend/app/ml/reports/`.

## Outputs

- `models/xgboost_model.json`, `calibrator.pkl`, `ordinal_encoder.pkl`, and
  `feature_schema.json`
- `analytics/threshold.json`, `calibration.json`, `lanes.json`, `shap.json`,
  and `impact.json`, shaped to match the current API contracts
- `reports/pipeline_report.json` with label agreement, split sizes, model
  metrics, and the dataset scope note

The split is 60% model training, 10% early-stopping validation, 10% probability
calibration, and 20% untouched final testing. The reported result describes
DataCo's global historical data; it does not establish performance on Indian
routes.

The predictor accepts a record using the DataCo feature names in
`models/feature_schema.json`. The current `/assess` request does not supply every
DataCo feature, so API integration needs an explicit feature mapping or a reduced
model feature set before using its probability for live requests.
