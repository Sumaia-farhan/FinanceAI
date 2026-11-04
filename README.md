# FinanceAI

FinanceAI is a cash-basis financial workspace for small businesses. The MVP covers income and expenses, budgets, invoices, receipts, reports, and an OpenRouter assistant grounded in authorized business records.

- `frontend/` contains the Next.js App Router application and feature modules.
- `backend/` contains the FastAPI modular monolith and versioned REST API.
- See the [architecture](docs/architecture.md), [system scope](docs/system-spec.md), [database design](docs/database.md), [API contract](docs/api.md), and [three-phase roadmap](docs/roadmap.md).

## Day 2

The frontend includes email/password registration, confirmation, sign-in, recovery and sign-out. Onboarding lets a verified user complete their profile and create or select a workspace. FastAPI provisions the profile and enforces membership checks. Workspace creation saves the organization, owner membership and starter categories in a single transaction.

Use the environment templates and the [Supabase configuration guide](docs/supabase.md) to connect a hosted project before running the application. The [health endpoint](docs/api.md) requires no hosted services. GitHub Actions checks the repository without installing packages. Hosted migration, browser flows, runtime tests, and builds are pending.
