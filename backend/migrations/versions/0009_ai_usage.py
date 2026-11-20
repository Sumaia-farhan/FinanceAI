"""Track provider usage and atomically reserve each workspace's daily quota."""

from alembic import op

revision = "0009_ai_usage"
down_revision = "0008_workspace_access"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE finance.ai_runs (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            org_id uuid NOT NULL REFERENCES finance.organizations(id),
            user_id uuid NOT NULL REFERENCES auth.users(id),
            usage_day date NOT NULL,
            kind text NOT NULL,
            model text NOT NULL,
            status text NOT NULL DEFAULT 'running' CHECK (status IN ('running','succeeded','failed')),
            input_tokens integer CHECK (input_tokens>=0),
            output_tokens integer CHECK (output_tokens>=0),
            cost numeric(18,8) CHECK (cost>=0),
            error_code text,
            created_at timestamptz NOT NULL DEFAULT now(),
            completed_at timestamptz,
            UNIQUE (org_id,id)
        )
    """)
    op.execute("CREATE INDEX ai_runs_daily_idx ON finance.ai_runs (org_id,usage_day)")
    op.execute("REVOKE ALL ON finance.ai_runs FROM PUBLIC,anon,authenticated,service_role")
    op.execute("GRANT SELECT,INSERT,UPDATE ON finance.ai_runs TO financeai_app")
    op.execute("""
        CREATE FUNCTION finance.reserve_ai_run(v_org uuid,v_user uuid,v_kind text,v_model text)
        RETURNS uuid LANGUAGE plpgsql AS $quota$
        DECLARE
            workspace finance.organizations%ROWTYPE;
            quota_day date;
            run_id uuid;
        BEGIN
            SELECT * INTO workspace FROM finance.organizations WHERE id=v_org FOR UPDATE;
            IF NOT FOUND OR NOT workspace.ai_enabled THEN
                RAISE SQLSTATE 'P7101' USING MESSAGE='AI is disabled for this workspace.';
            END IF;
            IF NOT EXISTS (SELECT 1 FROM finance.memberships WHERE org_id=v_org AND user_id=v_user) THEN
                RAISE SQLSTATE 'P7101' USING MESSAGE='Workspace membership is required.';
            END IF;
            quota_day := (now() AT TIME ZONE workspace.timezone)::date;
            IF (SELECT count(*) FROM finance.ai_runs r WHERE r.org_id=v_org AND r.usage_day=quota_day)
              >= workspace.ai_daily_limit THEN
                RAISE SQLSTATE 'P7102' USING MESSAGE='This workspace has reached its daily AI limit.';
            END IF;
            INSERT INTO finance.ai_runs (org_id,user_id,usage_day,kind,model)
            VALUES (v_org,v_user,quota_day,v_kind,v_model) RETURNING id INTO run_id;
            RETURN run_id;
        END;
        $quota$
    """)
    op.execute("REVOKE EXECUTE ON FUNCTION finance.reserve_ai_run(uuid,uuid,text,text) FROM PUBLIC")
    op.execute("GRANT EXECUTE ON FUNCTION finance.reserve_ai_run(uuid,uuid,text,text) TO financeai_app")


def downgrade() -> None:
    op.execute("DROP FUNCTION finance.reserve_ai_run(uuid,uuid,text,text)")
    op.execute("DROP TABLE finance.ai_runs")
