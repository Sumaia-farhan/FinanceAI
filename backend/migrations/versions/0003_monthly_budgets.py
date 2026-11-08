"""Add monthly expense-category budgets."""

from alembic import op

revision = "0003_monthly_budgets"
down_revision = "0002_transactions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE finance.budgets (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            org_id uuid NOT NULL REFERENCES finance.organizations(id),
            category_id uuid NOT NULL,
            category_type varchar(7) NOT NULL DEFAULT 'expense' CHECK (category_type = 'expense'),
            month date NOT NULL CHECK (extract(day FROM month) = 1),
            limit_amount numeric(18, 2) NOT NULL
                CHECK (limit_amount > 0 AND limit_amount <> 'NaN'::numeric),
            created_by uuid NOT NULL REFERENCES auth.users(id) ON DELETE RESTRICT,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT budgets_org_category_month_unique UNIQUE (org_id, category_id, month),
            CONSTRAINT budgets_category_fk FOREIGN KEY (org_id, category_id, category_type)
                REFERENCES finance.categories(org_id, id, type)
        )
    """)
    op.execute("CREATE INDEX budgets_org_month_idx ON finance.budgets (org_id, month)")
    op.execute("REVOKE ALL ON finance.budgets FROM PUBLIC, anon, authenticated, service_role")
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON finance.budgets TO financeai_app")


def downgrade() -> None:
    op.execute("DROP TABLE finance.budgets")
