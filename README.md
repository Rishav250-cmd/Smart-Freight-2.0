# Smart-Freight-2.0

SmartFreight is a full-stack shipment delay-risk application with a Next.js
frontend, FastAPI backend, and the frozen Saksham ML/analytics package.

## Repository layout

| Path | Responsibility |
| --- | --- |
| `frontend/` | Next.js App Router UI, MSW mocks, generated API types |
| `backend/app/` | FastAPI routes, services, schemas, ML integration |
| `backend/app/ml/` | XGBoost engine, transit model, analytics, QA, and model artifacts |
| `contracts/` | API request/response examples and OpenAPI contract |
| `data/` | Training and auxiliary datasets |

## Run the application

### Backend

From the repository root:

```powershell
python -m pip install -r requirements.txt
$env:PYTHONPATH = "$PWD\backend"
cd backend
Copy-Item .env.example .env -ErrorAction SilentlyContinue
uvicorn app.main:app --reload
```

API docs are at `http://127.0.0.1:8000/docs`; health is at
`http://127.0.0.1:8000/health`.

Backend settings are read from `backend/.env`:

| Variable | Purpose | Default |
| --- | --- | --- |
| `USE_MOCK` | Use fixtures (`true`) or live route/weather/model handling (`false`) | `true` |
| `GOOGLE_MAPS_SERVER_KEY` | Google Routes key; OSRM is used as fallback | empty |
| `ALLOWED_ORIGINS` | Allowed browser origins | `http://localhost:3000` |
| `CACHE_TTL_SECONDS` | Route and weather cache lifetime | `300` |

Keep the Google key server-side. Open-Meteo forecast requests do not need a key.
When mock mode is disabled, live `/assess` uses Google Routes with OSRM
fallback, Open-Meteo weather, and the Saksham ML engine. Live `/whatif` uses
the transit-time model. Recommendation, history, tracking, and analytics
remain fixture-backed.

Endpoints: `GET /health`, `POST /assess`, `POST /whatif`, `POST /recommend`,
`GET /history`, `GET /track/{id}`, and `GET /analytics/{threshold,impact,lanes,shap,calibration}`.

Run backend tests from `backend`:

```powershell
python -m pytest
```

### Frontend

```powershell
cd frontend
npm install
Copy-Item .env.local.example .env.local -ErrorAction SilentlyContinue
npm run dev
```

Open `http://localhost:3000`. Contract syncing and TypeScript generation run
with the frontend scripts:

```powershell
npm run sync:contracts
npm run gen:types
npm run lint
npm test
npm run build
```

Frontend `.env.local` settings:

| Variable | Purpose |
| --- | --- |
| `NEXT_PUBLIC_USE_MOCK` | `true` enables static MSW fixtures; `false` calls the live API |
| `NEXT_PUBLIC_API_URL` | API base URL, e.g. `http://localhost:8000` |
| `NEXT_PUBLIC_GOOGLE_MAPS_BROWSER_KEY` | Optional Places key; built-in Indian cities are used without it |

Keep `.env.local` local. The `/` form posts an assessment and shows the result
at `/result`; mock assessments are static examples and do not depend on input.
Current UI routes include `/whatif`, `/analytics`, `/lanes`, `/history`, and
`/tracking`; some are still in progress. The result map and detailed SHAP
visualization are also not complete.

## ML package

The Saksham package is integrated at `backend/app/ml/`. Live `POST /assess`
uses the frozen XGBoost engine, while weather, traffic, and news adjustments
remain rule-based and must be labelled as such in the UI.

Public mode mapping:

- `Standard Class` / `Second Class` -> `Surface`
- `First Class` / `Same Day` -> `Air`

The India model uses leakage-safe features, a held-out test set, XGBoost, and a
separate transit-time model for what-if analysis. Weather, traffic, and news
adjustments are transparent rule-based layers. DataCo lead-time transfer values
are global retail data, not India-specific measurements; carrier reliability is
simulated and labelled.

To retrain or regenerate artifacts from the repository root:

```powershell
python -m pip install -r backend/app/ml/requirements.txt
python -m backend.app.ml.train --trials 25 --timeout 600 --jobs 4
python -m backend.app.ml.analytics
python -m backend.app.ml.dataco
```

The package includes analytics JSON, test scores, QA output, model freeze
information, and results documentation:

- [Own results](backend/app/ml/RESULTS.md)
- [Judge Q&A](backend/app/ml/JUDGE_QA.md)
- [Frozen model manifest](backend/app/ml/models/MODEL_FREEZE.json)

For full model metrics and limitations, see [ML results](backend/app/ml/RESULTS.md).
