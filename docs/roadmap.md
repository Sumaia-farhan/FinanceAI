# FinanceAI development roadmap

## Remaining delivery batches

| Batch | Days | Sequence |
| --- | --- | --- |
| 1 | 7-9 | Invoice payments and voids, private receipts and jobs, reports and CSV. |
| 2 | 10-12 | Invitations and auditing, OpenRouter foundation, financial assistant. |
| 3 | 13-15 | Expense analysis and budget advice, receipt extraction and report narratives, release verification. |

Complete each day in order and verify its changes on GitHub before starting the next one.

## Phase 1 / Week 1 / Days 1-5: Foundation and financial core

| Day | Work and acceptance |
| --- | --- |
| 1 | Initialize the Next.js and FastAPI monorepo, environment templates, lint/typecheck configuration and initial CI. The repository scaffold includes a landing page and liveness route. Local package installation was skipped. |
| 2 | Supabase Auth, profiles, onboarding, organizations and membership checks are implemented. Hosted Supabase provisioning and auth acceptance are pending. |
| 3 | Category and transaction APIs and migrations, exact-money tests and tenant-access tests. Verify hosted acceptance once configured. |
| 4 | Dashboard analytics, inclusive date filters, monthly trends and expense categories implemented. GitHub Actions checks the shared analytics query against seeded PostgreSQL records. |
| 5 | Transaction forms, search, pagination, CSV export and monthly budgets with threshold alerts implemented. Repository checks cover CSV formatting and seeded budget spending. Signed-in browser acceptance remains pending. |

## Phase 2 / Week 2 / Days 6-10: Finance workflows and access

| Day | Work and acceptance |
| --- | --- |
| 6 | Invoice list and editor, exact line calculations, tenant-scoped API and guarded draft-to-issued workflow implemented. PostgreSQL CI exercises the workflow and freezing. |
| 7 | Add partial/full payments and voids. Record linked income atomically and test concurrency. |
| 8 | Private receipt upload, listing and preview, with PostgreSQL job leasing, a preparation worker and retries. Hosted bucket and worker acceptance remain pending. |
| 9 | Saved report snapshots, deterministic CSV and a metrics view, plus outstanding invoices on the dashboard. Verify hosted UI after configuration. |
| 10 | Invitation links, role changes, last-owner protection and append-only audit history. Hosted acceptance remains pending. |

## Phase 3 / Week 3 / Days 11-15: OpenRouter, verification and release

| Day | Work and acceptance |
| --- | --- |
| 11 | OpenRouter client, approved routing, model capability checks, opt-in and daily quotas with usage records. Live provider acceptance requires credentials and an approved route. |
| 12 | Private assistant history, bounded read-only tools, verified totals and linked evidence. Live provider acceptance requires configuration. |
| 13 | Add verified expense and budget evidence to assistant answers, plus suggestions limited to the workspace's active expense categories. |
| 14 | Vision extraction, confirmed receipt approval, narrative jobs and manual fallbacks implemented. Live provider and storage acceptance remain pending. |
| 15 | Repository release checks, a staging smoke script and deployment walkthrough are ready. Hosted migration, browser/build tests, live AI processing, deployment and the demo recording remain pending. |

Protect tenant isolation, precise money arithmetic, receipt confirmation and grounded answers throughout the MVP.
