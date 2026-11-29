# FinanceAI staging verification and release

## Provision the environment

- Use the hosted Supabase settings in [supabase.md](supabase.md). Create a private receipts bucket, then apply all revisions through `0011_receipt_review` with the migration role. Use a test project for staging.
- Configure the Next.js project root as `frontend/`. Set `APP_URL`, the public Supabase settings and the HTTPS API base URL including `/api/v1`. Add the exact frontend origin to the API's `CORS_ORIGINS`. The browser uploads receipts directly to FastAPI. Preview URLs expire 60 seconds after the API checks membership.
- Run the FastAPI process using ASGI entry point `app.main:app` and the worker using `python -m app.workers.runner` as distinct managed processes from `backend/`. Set database, Storage and OpenRouter credentials through the host's secret manager. Configure a 6 MB upload request limit at the proxy. Keep TLS enabled.
- Keep AI disabled until a workspace owner opts in and a synthetic request verifies the approved provider route and model capabilities. Configure provider keys and provider slugs before enabling AI.

## Release gates

1. Confirm GitHub Actions passed on the release commit. The checks use seeded PostgreSQL and standard-library tests for business rules.
2. Run the frontend lint, typecheck and build and the FastAPI integration tests in the configured dependency environment. Verify email confirmation, invitation links with a second account and workspace role restrictions in signed-in browser sessions.
3. Use the GitHub Actions **FinanceAI staging smoke** workflow on `main`. The default readiness run checks the script and creates no data. For a live run, select **Run against staging** and optionally **Include the approved OpenRouter route**. In the GitHub `staging` environment, set variables `FINANCEAI_SMOKE_API_URL` (ending in `/api/v1`), `FINANCEAI_SMOKE_SUPABASE_URL`, and `FINANCEAI_SMOKE_SUPABASE_PUBLISHABLE_KEY`, plus secrets `FINANCEAI_SMOKE_EMAIL` and `FINANCEAI_SMOKE_PASSWORD` for a dedicated confirmed staging user. The run creates a synthetic workspace and verifies exact cash totals, a partial invoice payment, a private receipt, budget thresholds and CSV. A separately supplied staging token is supported when running the script directly.
4. Record the demo using the synthetic workspace. Show the dashboard, transaction, budget, invoice partial payment, receipt review, report CSV and the verified assistant evidence if its live route passed. Record the deployed commit and any remaining verification gaps.

## Rollback

Record the current migration revision and take a database backup before release. If application verification fails, roll back the prior frontend, API and worker releases together. Preserve new financial records and attachments. Review schema compatibility and rehearse restoring the database before any database rollback.
