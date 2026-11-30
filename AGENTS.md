# Frontend rules

- Frontend lives only in `/frontend`. Never edit `/backend`, `/ml`, `/models` or `/contracts`.
- Stack: Next.js (App Router) + TypeScript, Tailwind CSS, shadcn/ui, React Hook Form + Zod, TanStack Query, MSW for mocks, openapi-typescript for API types.
- The API contract is `/contracts/*.json` plus the OpenAPI schema; frontend types are generated from it, never hand-written.
- Env vars: `NEXT_PUBLIC_USE_MOCK`, `NEXT_PUBLIC_API_URL`, `NEXT_PUBLIC_GOOGLE_MAPS_BROWSER_KEY`. Never commit `.env.local`.
- Design: dark "glass" theme (translucent cards with backdrop blur, subtle borders, soft gradient background), clean typography, accessible contrast. Landing page is minimal: a hero with the assessment form only.
- Anything simulated or rule-based is labelled as such in the UI.
- Git: all work on branch `Rishav_work`, commit after each step with the exact 3-word message I give, never push.
