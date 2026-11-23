"""Store receipt suggestions, approval linkage and optional report narrative state."""

from alembic import op

revision = "0011_receipt_review"
down_revision = "0010_ai_conversations"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE finance.receipts ADD COLUMN extracted_data jsonb,
        ADD COLUMN transaction_id uuid UNIQUE, ADD COLUMN reviewed_by uuid REFERENCES auth.users(id),
        ADD COLUMN reviewed_at timestamptz,
        ADD FOREIGN KEY (org_id,transaction_id) REFERENCES finance.transactions(org_id,id),
        ADD CHECK ((status='approved') = (transaction_id IS NOT NULL))
    """)
    op.execute("ALTER TABLE finance.reports ADD COLUMN narrative_error text")
    op.execute("GRANT UPDATE (status,narrative,narrative_error) ON finance.reports TO financeai_app")


def downgrade() -> None:
    op.execute("REVOKE UPDATE (status,narrative,narrative_error) ON finance.reports FROM financeai_app")
    op.execute("ALTER TABLE finance.reports DROP COLUMN narrative_error")
    op.execute("ALTER TABLE finance.receipts DROP COLUMN reviewed_at, DROP COLUMN reviewed_by, "
               "DROP COLUMN transaction_id, DROP COLUMN extracted_data")
