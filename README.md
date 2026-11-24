# FinanceAI

FinanceAI is a cash-basis financial workspace for small businesses. The MVP covers income and expenses, budgets, invoices, receipts, reports, and an OpenRouter assistant grounded in authorized business records.

- `frontend/` contains the Next.js App Router application and feature modules.
- `backend/` contains the FastAPI modular monolith and versioned REST API.
- See the [architecture](docs/architecture.md), [system scope](docs/system-spec.md), [database design](docs/database.md), [API contract](docs/api.md), and [three-phase roadmap](docs/roadmap.md).

## Day 2

The frontend includes email/password registration, confirmation, sign-in, recovery and sign-out. Onboarding lets a verified user complete their profile and create or select a workspace. FastAPI provisions the profile and enforces membership checks. Workspace creation saves the organization, owner membership and starter categories in a single transaction.

Use the environment templates and the [Supabase configuration guide](docs/supabase.md) to connect a hosted project before running the application. The [health endpoint](docs/api.md) requires no hosted services. GitHub Actions checks the repository without installing packages. Hosted migration, browser flows, runtime tests, and builds are pending.

## Day 3

The backend now supports categorizing and recording transactions, browsing and editing records, and voiding manual entries. Amounts are transmitted as decimal strings and stored as exact PostgreSQL numeric values. The [API contract](docs/api.md) lists the available routes. GitHub Actions exercises the migration constraints and decimal tests using tools already on the runner. The [database guide](docs/database.md) describes the application-level integration tests.

## Day 4

Select a workspace to open the dashboard, then choose a date range. The dashboard shows income, expenses, net cash flow, closing cash, monthly trends, and expense categories from posted records. The repository workflow runs the same analytics query against seeded PostgreSQL data, including opening cash, date boundaries, empty months, archived categories, voided entries, and another workspace's transactions.

## Day 5

Use **Transactions** to add, browse, edit, void or export workspace records. Use **Budgets** to set monthly expense-category limits and see spending at the 80% and 100% thresholds. The dashboard shows warnings for the month containing the selected end date. Hosted verification requires the latest migration and the configured Supabase environment.

## Day 6

Use **Invoices** to create, review, and issue a draft. Issuing sets the date in the workspace timezone and freezes the saved customer details, due date, and line items. No money is posted to the cash ledger at issuance. The repository workflow checks exact line rounding and the PostgreSQL draft-to-issued rules.

## Delivery batches

Days 7-9 add payments and reversals, private receipts and jobs, and deterministic report snapshots. Days 10-12 add invitations, role controls and audit history, OpenRouter opt-in and quotas, and an assistant with verified evidence. Days 13-15 add budget evidence and expense suggestions, receipt approval and report narratives, and release checks.

See the [roadmap](docs/roadmap.md) for sequencing and the [release guide](docs/release.md) for hosted verification. The repository checks use preinstalled tools. Live deployment, browser acceptance and OpenRouter processing require a configured host.
