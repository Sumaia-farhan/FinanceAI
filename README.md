# FinanceAI

> AI-powered financial management for small businesses.


FinanceAI is a full-stack, multi-tenant financial management platform that helps business owners track cash movements, income, expenses, invoices, receipts and budgets. OpenRouter-powered AI workflows turn verified financial records into understandable insights, identify spending patterns and extract information from receipt images.

FinanceAI is a cash-basis management application, not a banking platform, tax filing service, double-entry accounting system or investment adviser.

## Features

- **Authentication and organizations:** Secure sign-in, onboarding, organization switching, invitations and role-based access (Owner, Member, Viewer).
- **Financial dashboard:** Income, expenses, net cash flow, cash balance, monthly trends, category breakdowns and budget alerts.
- **Transactions and categories:** Record, edit, void, filter and export income and expenses; manage custom categories.
- **Budgets:** Monthly category limits, actual spending, remaining budget and threshold alerts.
- **Invoices:** Customer details, line items, due dates, partial manual payments and overdue status.
- **Receipt intelligence:** Upload receipt images, extract merchant/date/amount using a vision-capable LLM, review and approve an expense.
- **Financial reports:** Verified financial summaries, CSV exports and AI-generated narratives.
- **AI assistant:** Ask natural-language questions about organization records with traceable evidence.
- **Audit and settings:** Activity history, currency, timezone, usage limits and AI consent.

## Tech stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js App Router, React, TypeScript |
| UI and forms | Tailwind CSS, shadcn/ui, React Hook Form, Zod |
| Data fetching and charts | TanStack Query, Recharts |
| Backend | Python 3.12+, FastAPI, Pydantic, Uvicorn |
| Database | Supabase PostgreSQL, SQLAlchemy, Alembic, psycopg |
| Authentication | Supabase Auth; backend JWT verification |
| Storage | Supabase private Storage |
| AI | OpenRouter, httpx, structured outputs and tool calling |
| Background jobs | PostgreSQL-backed job queue and Python worker |
| Testing and CI | Pytest, Vitest, Playwright, GitHub Actions |

## System architecture

```mermaid
flowchart LR
    U[Business user] --> F[Next.js frontend]
    F --> A[FastAPI REST API]
    F --> AUTH[Supabase Auth]
    A --> S[Finance services]
    S --> R[Repositories]
    R --> DB[(PostgreSQL)]
    S --> ST[Private receipt storage]
    S --> AI[AI orchestration]
    S --> J[Job queue]
    J --> W[Python worker]
    W --> AI
    AI --> OR[OpenRouter]
    AI -->|Authorized read-only tools| S
```

The backend uses a modular monolith and service/repository pattern. The frontend never connects directly to finance tables. Financial calculations, permissions and record updates are handled by application code, not by the LLM.

## AI workflows

| Agent / workflow | Responsibility |
| --- | --- |
| Financial Assistant | Answers questions using authorized financial summaries and records. |
| Expense Analysis | Explains spending trends and suggests categories. |
| Budget Advisor | Explains budget usage and flags potential overspending. |
| Financial Report | Produces narratives from deterministic financial metrics. |
| Receipt Extraction | Extracts structured fields from receipt images for human review. |

Typical tools: `get_transactions`, `get_income_summary`, `get_expense_summary`, `get_budget_status`, `categorize_expense` and `generate_financial_report`.

AI request flow: authenticate → authorize organization → enforce quota → retrieve verified data / invoke approved tools → call OpenRouter → validate response → return evidence and save permitted history.

Receipt extraction and reports run as background jobs. AI suggestions never post a transaction automatically. All money uses fixed decimal arithmetic and API decimal strings.

## Repository structure

```text
finance-ai/
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   ├── features/
│   │   │   ├── auth/
│   │   │   ├── dashboard/
│   │   │   ├── transactions/
│   │   │   ├── categories/
│   │   │   ├── budgets/
│   │   │   ├── invoices/
│   │   │   ├── receipts/
│   │   │   ├── reports/
│   │   │   ├── assistant/
│   │   │   └── settings/
│   │   ├── components/
│   │   └── lib/
│   └── tests/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/
│   │   ├── api/v1/
│   │   ├── modules/
│   │   ├── ai/
│   │   │   ├── providers/
│   │   │   ├── agents/
│   │   │   ├── tools/
│   │   │   └── prompts/
│   │   ├── database/
│   │   ├── integrations/
│   │   └── workers/
│   ├── migrations/
│   ├── tests/
│   └── pyproject.toml
├── docs/
├── .github/workflows/
├── .gitignore
└── README.md
```

Each backend module follows `router.py → service.py → repository.py` and includes domain models and validation schemas.

## Database overview

| Domain | Tables |
| --- | --- |
| Identity | profiles, organizations, memberships, invitations |
| Finance | categories, transactions, budgets |
| Invoicing | invoices, invoice_items, invoice_payments |
| Documents and jobs | receipts, reports, jobs |
| AI | conversations, messages, ai_runs, tool_runs |
| Integrity | audit_logs, idempotency_keys |

All tenant records carry an organization ID. Unique constraints, row locks and atomic PostgreSQL transactions prevent duplicate receipt approvals and payments. Posted transactions are voided rather than silently deleted. Invoices become income only when payment is recorded. A single currency is used per organization.

## API overview

Base URL: `http://localhost:8000/api/v1`. Authenticated routes use bearer access tokens. Organization-scoped routes below are relative to `/organizations/{orgId}`.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /health (global) | Health check |
| GET / POST | /organizations (global) | List or create organizations |
| GET / POST / PATCH | /transactions | List, create or edit transactions (edit uses ID) |
| POST | /transactions/{id}/void | Void a transaction |
| GET / POST | /categories, /budgets | Manage categories and budgets |
| GET / POST | /invoices | List or create invoices |
| POST | /invoices/{id}/payments | Record payment |
| GET | /analytics/summary | Financial dashboard |
| POST | /receipts | Upload receipt |
| POST | /receipts/{id}/approve | Approve receipt expense |
| GET / POST | /reports | List or generate reports |
| GET | /jobs/{id} | Background job status |
| POST | /ai/chat | Financial assistant |
| POST | /ai/categorize | Suggest expense category |
| GET | /ai/usage | AI usage |

Interactive API documentation: [Swagger UI](http://localhost:8000/docs) once the backend is running.

## Local development

The commands below describe the intended repository scaffold; they will work once its dependencies, migrations and entry points are implemented.

### Prerequisites

- Git, Node.js LTS and npm
- Python 3.12+
- Supabase project with Auth, PostgreSQL and a private `receipts` bucket
- OpenRouter account and API key (optional for non-AI features)

### Environment variables

Create `frontend/.env.local`:

```dotenv
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1
NEXT_PUBLIC_SUPABASE_URL=
NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=
```

Create `backend/.env`:

```dotenv
APP_ENV=development
CORS_ORIGINS=http://localhost:3000
DATABASE_URL=
MIGRATION_DATABASE_URL=
SUPABASE_URL=
SUPABASE_SECRET_KEY=
SUPABASE_JWT_ISSUER=
SUPABASE_JWT_AUDIENCE=
RECEIPT_BUCKET=receipts
OPENROUTER_API_KEY=
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
AI_DEFAULT_MODEL=openai/gpt-4.1-mini
AI_AGENT_MODEL=openai/gpt-4.1-mini
AI_VISION_MODEL=openai/gpt-4.1-mini
AI_MAX_AGENT_STEPS=5
AI_MAX_TOOL_CALLS=8
AI_TIMEOUT=60
```

Use separate restricted runtime and migration credentials. Never commit either environment file. Verify configured model availability, capabilities, provider data policies and costs before using real data.

### Run backend

From the repository root:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e .
alembic upgrade head
uvicorn app.main:app --reload
```

In a second terminal, activate the same environment and run `python -m app.workers.runner` from `backend/`.

### Run frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). Backend: [http://localhost:8000/docs](http://localhost:8000/docs).

## Security and quality

- Verify membership and authorization on every finance route and worker run.
- Keep Supabase secret keys and OpenRouter credentials exclusively on the backend.
- Use private receipt storage, validated uploads and limited AI tool access.
- Require approval for AI-extracted financial information and use synthetic demo data.
- Test totals, tenant isolation, concurrent payments, duplicate approvals, AI output validation and critical end-to-end flows.
- Run backend tests with `pytest` from the configured backend environment; frontend lint and tests through the package scripts once configured.




