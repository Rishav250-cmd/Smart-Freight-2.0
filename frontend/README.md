# SmartFreight frontend

Next.js App Router frontend for shipment delay assessment. The landing page submits an `AssessRequest`; a successful response is shown on `/result` and kept in `sessionStorage` for the current browser tab.

## Install and run

```bash
cd frontend
npm install
cp .env.local.example .env.local
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). The development server syncs the JSON contracts before starting. Keep `.env.local` on your machine; it is ignored by Git.

## Environment variables

| Variable | Purpose |
| --- | --- |
| `NEXT_PUBLIC_USE_MOCK` | `true` starts the MSW browser worker and uses checked-in response fixtures; `false` sends requests to the live API. |
| `NEXT_PUBLIC_API_URL` | API base URL, such as `http://localhost:8000`. Required by the typed fetch client in live mode. |
| `NEXT_PUBLIC_GOOGLE_MAPS_BROWSER_KEY` | Optional browser key for Google Places autocomplete. When empty, PlaceInput uses the built-in Indian city list. |

### Mock API

Set `NEXT_PUBLIC_USE_MOCK=true` in `.env.local`, then restart `npm run dev`. The `/` form submits to the MSW `/assess` fixture, stores the request and response, and navigates to `/result`. Mock responses are illustrative static fixtures; they do not vary with the submitted request.

### Live API

Set `NEXT_PUBLIC_USE_MOCK=false` and point `NEXT_PUBLIC_API_URL` to the running FastAPI service, for example `http://localhost:8000`. Restart the frontend after changing either variable. The browser client calls the same typed API paths against that base URL.

## Contracts and generated types

The source contract is `../contracts/openapi.json`; generated TypeScript is `src/lib/api/schema.d.ts`.

```bash
npm run sync:contracts  # copy /contracts/*.json into src/mocks/contracts/
npm run gen:types       # regenerate src/lib/api/schema.d.ts from OpenAPI
```

`predev` and `prebuild` run contract sync automatically. Run `npm run lint`, `npm test`, and `npm run build` for local checks.

## Day 1 routes and Day 2 follow-up

- `/` — assessment form; the “Fill sample” helper appears in development.
- `/result` — risk summary, breakdown, route metrics, weather points, expected delay, and next-step links.
- `/result` map card — placeholder: “Map coming Day 2”; shows the encoded polyline length, not a rendered map.
- `/result` “Why this score” card — SHAP placeholder; currently lists `shap_top5` values when present, without a full explanation visualization.
- `/whatif` — “Coming Day 2” route shell; no scenario form or result view yet.
- `/analytics` — “Coming Day 2” route shell; no analytics charts yet.
- `/lanes` — “Coming Day 2” route shell; no lane view yet.
- `/history` — “Coming Day 2” route shell; no history query/view yet.
- `/tracking` — “Coming Day 2” route shell; no tracking lookup/map yet.
- `/dev/api` and `/dev/place` — development verification pages.

## Contract notes for Day 2

- The assessment form sends the eight `AssessRequest` fields using the generated types. Shipping mode values match the OpenAPI enum, `departure_time` is converted from the local input to an ISO date-time, and the request/response objects are not extended with frontend-only fields.
- The frontend requires `scheduled_days >= 1`; OpenAPI says `>= 0`, while the backend applies the `>= 1` rule to inter-city routes. The stricter form rule is intentional for the current route assessment flow.
- `department` remains a text input because OpenAPI defines it as a string. `backend/app/ml/models/feature_schema.json` identifies “Department Name” as categorical but does not list allowed values, so it does not provide options for a select.
- The response schema constrains weather severity to `0..1`; the UI displays it as a percentage and uses rule-based stable/caution/critical cutoffs at `0.35` and `0.7`. Confirm these cutoffs with the backend context configuration when integrating live severity semantics.
- OpenAPI types `ShapFactor.impact` as a number but does not state its unit. The Day 1 placeholder currently formats it with a percent sign; confirm the intended SHAP units before building the Day 2 explanation view.
- `signals_available` has the three contract keys `route_traffic`, `weather`, and `news`. The breakdown UI dims the corresponding segment when a key is false; current assessment mock data marks all three available.
- Weather, traffic, and news adjustments are rule-based. The mock `/assess` fixture is static and should not be interpreted as an input-sensitive model prediction.
