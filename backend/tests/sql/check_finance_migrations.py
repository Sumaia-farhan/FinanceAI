"""Exercise the actual revision SQL against the runner's stock PostgreSQL."""

import re
import runpy
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

backend_dir = Path(__file__).resolve().parents[2]
revision_dir = backend_dir / "migrations" / "versions"


def render_migrations() -> None:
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
    print(Path(__file__).with_name("finance_integrity.sql").read_text())
    render_dashboard_checks()
    render_budget_checks()
    print(Path(__file__).with_name("invoice_workflow.sql").read_text())
    print(Path(__file__).with_name("payment_workflow.sql").read_text())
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


if __name__ == "__main__":
    render_migrations()
