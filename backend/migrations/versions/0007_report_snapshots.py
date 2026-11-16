"""Store deterministic cash-basis report snapshots."""

from alembic import op

revision = "0007_report_snapshots"
down_revision = "0006_receipts_and_jobs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE finance.reports (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            org_id uuid NOT NULL REFERENCES finance.organizations(id),
            from_date date NOT NULL,
            to_date date NOT NULL,
            kind text NOT NULL CHECK (kind IN ('monthly','custom')),
            status text NOT NULL DEFAULT 'ready' CHECK (status IN ('pending','ready','failed')),
            metrics jsonb NOT NULL CHECK (jsonb_typeof(metrics)='object'),
            narrative text,
            created_by uuid NOT NULL REFERENCES auth.users(id),
            created_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (org_id,id),
            CHECK (to_date-from_date BETWEEN 0 AND 365)
        )
    """)
    op.execute("CREATE INDEX reports_org_created_idx ON finance.reports (org_id,created_at DESC,id)")
    op.execute("REVOKE ALL ON finance.reports FROM PUBLIC, anon, authenticated, service_role")
    op.execute("GRANT SELECT, INSERT ON finance.reports TO financeai_app")


def downgrade() -> None:
    op.execute("DROP TABLE finance.reports")
