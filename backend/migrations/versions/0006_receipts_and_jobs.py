"""Add private receipt metadata and a database-backed job queue."""

from alembic import op

revision = "0006_receipts_and_jobs"
down_revision = "0005_invoice_payments"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE finance.receipts (
            id uuid PRIMARY KEY,
            org_id uuid NOT NULL REFERENCES finance.organizations(id),
            object_key text NOT NULL UNIQUE,
            mime_type text NOT NULL CHECK (mime_type IN ('image/jpeg', 'image/png', 'image/webp')),
            bytes integer NOT NULL CHECK (bytes BETWEEN 1 AND 5242880),
            sha256 varchar(64) NOT NULL,
            status text NOT NULL DEFAULT 'queued'
                CHECK (status IN ('queued','review','approved','rejected','failed')),
            failure_code text,
            uploaded_by uuid NOT NULL REFERENCES auth.users(id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (org_id, id),
            UNIQUE (org_id, sha256)
        )
    """)
    op.execute("""
        CREATE TABLE finance.jobs (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            org_id uuid NOT NULL REFERENCES finance.organizations(id),
            kind text NOT NULL,
            entity_id uuid NOT NULL,
            status text NOT NULL DEFAULT 'queued'
                CHECK (status IN ('queued','running','done','failed')),
            attempts integer NOT NULL DEFAULT 0 CHECK (attempts BETWEEN 0 AND 3),
            run_after timestamptz NOT NULL DEFAULT now(),
            lease_until timestamptz,
            lease_token uuid,
            last_error_code text,
            created_by uuid NOT NULL REFERENCES auth.users(id),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CHECK ((status = 'running') = (lease_until IS NOT NULL AND lease_token IS NOT NULL))
        )
    """)
    op.execute("CREATE INDEX receipts_org_created_idx ON finance.receipts (org_id, created_at DESC, id)")
    op.execute("CREATE INDEX jobs_ready_idx ON finance.jobs (kind, status, run_after, lease_until)")
    op.execute("""
        CREATE UNIQUE INDEX jobs_active_entity_idx ON finance.jobs (org_id, kind, entity_id)
        WHERE status IN ('queued', 'running')
    """)
    op.execute("REVOKE ALL ON finance.receipts, finance.jobs FROM PUBLIC, anon, authenticated, service_role")
    op.execute("GRANT SELECT, INSERT, UPDATE ON finance.receipts, finance.jobs TO financeai_app")


def downgrade() -> None:
    op.execute("DROP TABLE finance.jobs, finance.receipts")
