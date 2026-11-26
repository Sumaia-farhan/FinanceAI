"""Exercise the actual revision SQL against the runner's stock PostgreSQL."""

import re
import runpy
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

backend_dir = Path(__file__).resolve().parents[2]
revision_dir = backend_dir / "migrations" / "versions"


def render_migrations(*, schema_only: bool = False) -> None:
    alembic = ModuleType("alembic")
    alembic.op = SimpleNamespace(execute=lambda sql: print(sql.strip().rstrip(";") + ";"))
    sys.modules["alembic"] = alembic

    print("BEGIN;")
    print("CREATE ROLE anon; CREATE ROLE authenticated; CREATE ROLE service_role;")
    print("CREATE ROLE financeai_app; CREATE SCHEMA auth;")
    print("CREATE TABLE auth.users (id uuid PRIMARY KEY);")
    paths = sorted(revision_dir.glob("*.py"))
    revisions = [runpy.run_path(str(path)) for path in paths]
    for revision in revisions:
        revision["upgrade"]()
    if schema_only:
        print("COMMIT;")
        return
    print(Path(__file__).with_name("finance_integrity.sql").read_text())
    render_dashboard_checks()
    render_budget_checks()
    print(Path(__file__).with_name("invoice_workflow.sql").read_text())
    print(Path(__file__).with_name("payment_workflow.sql").read_text())
    render_receipt_checks()
    print(Path(__file__).with_name("report_snapshot.sql").read_text())
    print(Path(__file__).with_name("access_audit.sql").read_text())
    print(Path(__file__).with_name("ai_quota.sql").read_text())
    print(Path(__file__).with_name("release_workflow.sql").read_text())
    for revision in reversed(revisions):
        revision["downgrade"]()
    print("ROLLBACK;")


def render_dashboard_checks() -> None:
    sql = runpy.run_path(str(backend_dir / "app/modules/analytics/queries.py"))["DASHBOARD_SQL"]
    cases = (
        ("dashboard_months", "2026-01-15", "2026-03-10", "month", "expense"),
        ("dashboard_day", "2026-03-10", "2026-03-10", "day", "income"),
        ("dashboard_before_opening", "2025-12-01", "2025-12-31", "month", "expense"),
    )
    print(Path(__file__).with_name("dashboard_seed.sql").read_text())
    for table, from_date, to_date, bucket, kind in cases:
        parameters = {
            "org_id": "10000000-0000-4000-8000-000000000004",
            "from_date": from_date,
            "to_date": to_date,
            "bucket": bucket,
            "category_type": kind,
        }
        statement = re.sub(
            r"(?<!:):([a-z_]+)", lambda match: "'" + parameters[match[1]] + "'", sql,
        )
        print(f"CREATE TEMP TABLE {table} AS {statement.strip()};")
    print(Path(__file__).with_name("dashboard_assertions.sql").read_text())


def render_budget_checks() -> None:
    sql = runpy.run_path(str(backend_dir / "app/modules/budgets/queries.py"))["BUDGET_USAGE_SQL"]
    parameters = {
        "org_id": "'10000000-0000-4000-8000-000000000004'",
        "month": "'2026-04-01'",
        "budget_id": "NULL",
    }
    statement = re.sub(r"(?<!:):([a-z_]+)", lambda match: parameters[match[1]], sql)
    print(Path(__file__).with_name("budget_seed.sql").read_text())
    print(f"CREATE TEMP TABLE budget_usage AS {statement.strip()};")
    print(Path(__file__).with_name("budget_assertions.sql").read_text())

 
def render_receipt_checks() -> None:
    queries = runpy.run_path(str(backend_dir / "app/workers/queries.py"))
    print(Path(__file__).with_name("receipt_jobs.sql").read_text())
    print("CREATE TEMP TABLE claimed_job AS WITH acquired AS (" +
          queries["CLAIM_RECEIPT_JOB"].strip() + ") SELECT * FROM acquired;")
    print("""
        DO $receipt$ BEGIN
            IF (SELECT count(*) FROM claimed_job WHERE attempts=1 AND lease_token IS NOT NULL) <> 1 THEN
                RAISE EXCEPTION 'Queued receipt did not acquire a lease';
            END IF;
        END $receipt$;
        UPDATE finance.jobs SET lease_until=now()-interval '1 second', attempts=3
          WHERE kind='receipt_prepare';
    """)
    print(queries["EXPIRE_RECEIPT_JOBS"].strip() + ";")
    print("""
        DO $receipt$ BEGIN
            IF NOT EXISTS (SELECT 1 FROM finance.receipts WHERE status='failed' AND failure_code='lease_expired') THEN
                RAISE EXCEPTION 'Exhausted receipt lease did not reach failed state';
            END IF;
        END $receipt$;
        RESET ROLE;
    """)


if __name__ == "__main__":
    render_migrations(schema_only="--schema-only" in sys.argv)
