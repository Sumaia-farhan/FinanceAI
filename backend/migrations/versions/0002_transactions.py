"""Add the scoped transaction ledger and finish category permissions."""

from alembic import op

revision = "0002_transactions"
down_revision = "0001_identity_and_tenancy"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE finance.organizations
        ADD CONSTRAINT organizations_id_currency_unique UNIQUE (id, currency)
    """)
    op.execute("""
        ALTER TABLE finance.categories
        ADD CONSTRAINT categories_org_id_type_unique UNIQUE (org_id, id, type)
    """)
    op.execute("""
        CREATE TABLE finance.transactions (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            org_id uuid NOT NULL,
            type varchar(7) NOT NULL CHECK (type IN ('income', 'expense')),
            amount numeric(18, 2) NOT NULL CHECK (amount > 0 AND amount <> 'NaN'::numeric),
            currency varchar(3) NOT NULL,
            occurred_on date NOT NULL,
            category_id uuid,
            description varchar(300) NOT NULL CHECK (length(btrim(description)) > 0),
            merchant varchar(150),
            source varchar(20) NOT NULL DEFAULT 'manual'
                CHECK (source IN ('manual', 'receipt', 'invoice_payment')),
            status varchar(6) NOT NULL DEFAULT 'posted' CHECK (status IN ('posted', 'void')),
            created_by uuid NOT NULL REFERENCES auth.users(id) ON DELETE RESTRICT,
            voided_at timestamptz,
            voided_by uuid REFERENCES auth.users(id) ON DELETE RESTRICT,
            void_reason varchar(300),
            create_key varchar(128),
            create_hash varchar(64),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT transactions_org_currency_fk FOREIGN KEY (org_id, currency)
                REFERENCES finance.organizations(id, currency),
            CONSTRAINT transactions_category_fk FOREIGN KEY (org_id, category_id, type)
                REFERENCES finance.categories(org_id, id, type),
            CONSTRAINT transactions_org_id_unique UNIQUE (org_id, id),
            CONSTRAINT transactions_create_key_unique UNIQUE (org_id, created_by, create_key),
            CONSTRAINT transactions_create_key_pair CHECK ((create_key IS NULL) = (create_hash IS NULL)),
            CONSTRAINT transactions_void_state CHECK (
                (status = 'posted' AND voided_at IS NULL AND voided_by IS NULL AND void_reason IS NULL)
                OR (status = 'void' AND voided_at IS NOT NULL AND voided_by IS NOT NULL
                    AND void_reason IS NOT NULL AND length(btrim(void_reason)) > 0)
            )
        )
    """)
    op.execute("""
        CREATE INDEX transactions_org_posted_date_idx ON finance.transactions
        (org_id, occurred_on DESC) WHERE status = 'posted'
    """)
    op.execute("""
        CREATE INDEX transactions_org_category_date_idx ON finance.transactions
        (org_id, category_id, occurred_on)
    """)
    op.execute("CREATE INDEX categories_org_type_idx ON finance.categories (org_id, type)")
    op.execute("REVOKE ALL ON finance.transactions FROM PUBLIC, anon, authenticated, service_role")
    op.execute("GRANT SELECT, UPDATE ON finance.categories TO financeai_app")
    op.execute("GRANT SELECT, INSERT, UPDATE ON finance.transactions TO financeai_app")


def downgrade() -> None:
    op.execute("DROP TABLE finance.transactions")
    op.execute("REVOKE SELECT, UPDATE ON finance.categories FROM financeai_app")
    op.execute("DROP INDEX finance.categories_org_type_idx")
    op.execute("ALTER TABLE finance.categories DROP CONSTRAINT categories_org_id_type_unique")
    op.execute("ALTER TABLE finance.organizations DROP CONSTRAINT organizations_id_currency_unique")
