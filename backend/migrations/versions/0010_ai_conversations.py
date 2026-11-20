"""Store user-private assistant conversations and verified response evidence."""

from alembic import op

revision = "0010_ai_conversations"
down_revision = "0009_ai_usage"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE finance.ai_conversations (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org_id uuid NOT NULL REFERENCES finance.organizations(id),
            user_id uuid NOT NULL REFERENCES auth.users(id), title text NOT NULL,
            archived_at timestamptz, created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(), UNIQUE(org_id,id)
        )
    """)
    op.execute("""
        CREATE TABLE finance.ai_messages (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(), position bigint GENERATED ALWAYS AS IDENTITY,
            org_id uuid NOT NULL, conversation_id uuid NOT NULL, role text NOT NULL CHECK (role IN ('user','assistant')),
            content text NOT NULL, evidence jsonb NOT NULL DEFAULT '[]'::jsonb, created_at timestamptz NOT NULL DEFAULT now(),
            FOREIGN KEY (org_id,conversation_id) REFERENCES finance.ai_conversations(org_id,id)
        )
    """)
    op.execute("CREATE INDEX ai_conversations_scope_idx ON finance.ai_conversations (org_id,user_id,updated_at DESC)")
    op.execute("CREATE INDEX ai_messages_order_idx ON finance.ai_messages (org_id,conversation_id,position)")
    op.execute("REVOKE ALL ON finance.ai_conversations,finance.ai_messages FROM PUBLIC,anon,authenticated,service_role")
    op.execute("GRANT SELECT,INSERT,UPDATE ON finance.ai_conversations TO financeai_app")
    op.execute("GRANT SELECT,INSERT ON finance.ai_messages TO financeai_app")
    op.execute("GRANT USAGE ON SEQUENCE finance.ai_messages_position_seq TO financeai_app")


def downgrade() -> None:
    op.execute("DROP TABLE finance.ai_messages,finance.ai_conversations")
