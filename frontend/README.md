# SmartFreight frontend

Next.js App Router frontend for shipment delay assessment. The form submits the generated `AssessRequest` type; successful assessments are saved for the current browser tab and shown on `/result`.

## Run locally

```bash
cd frontend
npm install
cp .env.local.example .env.local
npm run dev
```

The development and build scripts sync the JSON API contracts before running. Keep `.env.local` on your machine; Git ignores it.

## Environment variables

| Variable | Purpose |
| --- | --- |
| `NEXT_PUBLIC_USE_MOCK` | `true` starts the MSW browser worker and uses checked-in fixtures; `false` sends typed requests to the live API. |
| `NEXT_PUBLIC_API_URL` | Live API base URL, such as `http://localhost:8000`. Required when mocks are off; mock mode defaults to `http://localhost:8000`. |
| `NEXT_PUBLIC_GOOGLE_MAPS_BROWSER_KEY` | Optional browser key for Google Maps and Places. Without it, place search uses the built-in city list and route cards show an SVG preview. |

Restart the frontend after changing an environment variable.

## Pages

- `/` — shipment assessment form with origin, destination, shipping mode, and shipment details.
- `/result` — risk gauge, risk breakdown, route summary and map, weather, expected delay, SHAP explanation, and next-step links.
- `/analytics` — four chart tabs: threshold performance (including a keyboard-operable threshold slider), operational impact, model calibration, and feature importance.
- `/lanes` — region-by-shipping-mode heatmap with actual late-rate and predicted-risk views, plus the latest assessment route map.
- `/whatif`, `/history`, and `/tracking` — coming-soon pages; scenario analysis, history browsing, and tracking lookup are planned for Day 3.
- `/dev/api` and `/dev/place` — development verification pages.

## Data source and map behavior

Analytics cards show a `DataSourceBadge`. `X-Data-Source: mock` produces **Sample data**; `X-Data-Source: real` produces **Live**. If the header is missing or has another value, the label falls back to `NEXT_PUBLIC_USE_MOCK`. The impact tab also marks its assumed intervention estimate as a **Simulation**. Mock assessment fixtures are static examples and do not change with the submitted form values. Analytics and lane estimates may also be simulated, as noted in the interface.

With `NEXT_PUBLIC_GOOGLE_MAPS_BROWSER_KEY` set, route cards render a Google map. Without a key, they decode the route polyline into a dark-theme SVG preview labelled **“Map preview (Maps key not set)”**; the preview has no map tiles. Both modes show route status, weather severity, and traffic ratio. A missing route is labelled **“Route not available”**.

## Contracts and checks

The source contracts are in `../contracts/`; generated API types are in `src/lib/api/schema.d.ts`.

```bash
npm run sync:contracts
npm run gen:types
npm run lint
npm test
npm run build
```

## Known follow-up items

- Implement `/whatif` against `POST /whatif`, `/history` against `GET /history`, and `/tracking` against `GET /track/{id}`. Their current pages are coming-soon shells.
- The `POST /recommend` endpoint and mock handler have no frontend page or action yet.
- The `/lanes` map card uses the latest assessment saved in the current browser tab and shows “Route not available” if no saved route is present.
- Connect the frontend to a running API with `NEXT_PUBLIC_USE_MOCK=false` and `NEXT_PUBLIC_API_URL` set, then verify the full assessment and analytics flows against live responses. Current end-to-end checks use MSW fixtures.
- The assessment department field is free text. The contract does not define allowed department values, so a contract-backed select cannot be populated yet.
- The impact analytics contract requires `is_simulation: true`, but the frontend analytics validator and client type currently allow it to be omitted.
- The analytics badge depends on `X-Data-Source`, which is used by the client but is not declared in OpenAPI. Coordinate this header with the live API.
- History items and tracking events are open-ended objects in the contract; more specific fields may be needed to define their Day 3 UI.
- Verify the live API’s SHAP impact units and weather severity semantics. The explanation labels SHAP values as signed model-output units; weather dots use frontend severity cutoffs.
