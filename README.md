# FinanceAI

FinanceAI is a cash-basis financial workspace for small businesses. The MVP covers income and expenses, budgets, invoices, receipts, reports, and an OpenRouter assistant grounded in authorized business records.

## Repository

- `frontend/` contains the Next.js App Router application and feature modules.
- `backend/` contains the FastAPI modular monolith and versioned REST API.
- [Architecture](docs/architecture.md), [system scope](docs/system-spec.md), [database design](docs/database.md), and [API contract](docs/api.md) record the implementation boundaries.
- [Roadmap](docs/roadmap.md) divides the 15 development days into three five-day phases.

## Day 1

The landing page and the public `GET /api/v1/health` endpoint are the initial entry points. Copy settings from `frontend/.env.example` and `backend/.env.example` when configuring a runtime. The frontend template contains public settings. Keep database, storage, and OpenRouter credentials on the backend.

Frontend scripts define `dev`, `build`, `lint` and `typecheck`. The ASGI entry point is `app.main:app` from `backend/`. GitHub Actions validates manifests and source syntax using runner-provided tools. Runtime lint, type checking, builds and smoke tests require dependencies and are pending. Supabase cloud provisioning is pending.
