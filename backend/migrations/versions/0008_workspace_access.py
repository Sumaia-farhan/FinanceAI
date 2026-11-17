"""Workspace invitations, constrained membership changes and immutable audit events."""

from alembic import op

revision = "0008_workspace_access"
down_revision = "0007_report_snapshots"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE finance.invitations (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            org_id uuid NOT NULL REFERENCES finance.organizations(id),
            email varchar(254) NOT NULL,
            role varchar(10) NOT NULL CHECK (role IN ('member','viewer')),
            token_hash varchar(64) NOT NULL UNIQUE,
            invited_by uuid NOT NULL REFERENCES auth.users(id),
            expires_at timestamptz NOT NULL,
            accepted_at timestamptz,
            revoked_at timestamptz,
            created_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("""
        CREATE UNIQUE INDEX invitations_active_email ON finance.invitations (org_id,email)
            WHERE accepted_at IS NULL AND revoked_at IS NULL
    """)
    op.execute("""
        CREATE TABLE finance.audit_logs (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            org_id uuid NOT NULL REFERENCES finance.organizations(id),
            actor_id uuid,
            entity_type text NOT NULL,
            entity_id uuid NOT NULL,
            action text NOT NULL,
            change_summary jsonb NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX audit_logs_org_created_idx ON finance.audit_logs (org_id,created_at DESC,id)")
    op.execute("""
        CREATE FUNCTION finance.record_audit_event() RETURNS trigger
        LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,finance AS $audit$
        DECLARE
            actor uuid := NULLIF(current_setting('finance.actor_id',true),'')::uuid;
            supplied jsonb;
        BEGIN
            IF actor IS NULL THEN RETURN NULL; END IF;
            supplied := CASE WHEN TG_OP='DELETE' THEN to_jsonb(OLD) ELSE to_jsonb(NEW) END;
            INSERT INTO finance.audit_logs (org_id,actor_id,entity_type,entity_id,action,change_summary)
            VALUES ((supplied->>'org_id')::uuid,actor,TG_TABLE_NAME,(supplied->>'id')::uuid,lower(TG_OP),
                    jsonb_strip_nulls(jsonb_build_object(
                        'previous_role',CASE WHEN TG_OP='INSERT' THEN NULL ELSE to_jsonb(OLD)->'role' END,
                        'role',supplied->'role','status',supplied->'status','amount',supplied->'amount',
                        'previous_status',CASE WHEN TG_OP='INSERT' THEN NULL ELSE to_jsonb(OLD)->'status' END
                    )));
            RETURN NULL;
        END;
        $audit$
    """)
    for table in ("memberships", "invitations", "transactions", "categories", "budgets",
                  "invoices", "invoice_payments", "receipts", "reports"):
        op.execute(f"""
            CREATE TRIGGER audit_workspace_change AFTER INSERT OR UPDATE OR DELETE ON finance.{table}
            FOR EACH ROW EXECUTE FUNCTION finance.record_audit_event()
        """)
    op.execute("REVOKE ALL ON finance.invitations,finance.audit_logs FROM PUBLIC,anon,authenticated,service_role")
    op.execute("REVOKE EXECUTE ON FUNCTION finance.record_audit_event() FROM PUBLIC")
    op.execute("GRANT SELECT,INSERT,UPDATE ON finance.invitations TO financeai_app")
    op.execute("GRANT SELECT ON finance.audit_logs TO financeai_app")
    op.execute("GRANT UPDATE,DELETE ON finance.memberships TO financeai_app")


def downgrade() -> None:
    for table in ("memberships", "invitations", "transactions", "categories", "budgets",
                  "invoices", "invoice_payments", "receipts", "reports"):
        op.execute(f"DROP TRIGGER audit_workspace_change ON finance.{table}")
    op.execute("DROP FUNCTION finance.record_audit_event()")
    op.execute("REVOKE UPDATE,DELETE ON finance.memberships FROM financeai_app")
    op.execute("DROP TABLE finance.audit_logs,finance.invitations")
