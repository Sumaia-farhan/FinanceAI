"""Exercise the actual revision SQL against the runner's stock PostgreSQL."""

import runpy
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

revision_dir = Path(__file__).resolve().parents[2] / "migrations" / "versions"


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
    for revision in reversed(revisions):
        revision["downgrade"]()
    print("ROLLBACK;")


if __name__ == "__main__":
    render_migrations()
