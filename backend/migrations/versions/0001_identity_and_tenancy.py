"""Create the private identity, organization, membership and category tables."""

from alembic import op

revision = "0001_identity_and_tenancy"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA finance")
    op.execute("REVOKE ALL ON SCHEMA finance FROM PUBLIC, anon, authenticated, service_role")
    op.execute("""
        CREATE TABLE finance.profiles (
            id uuid PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
            full_name varchar(100) NOT NULL DEFAULT '',
            avatar_url varchar(2048),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("""
        CREATE TABLE finance.organizations (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            name varchar(100) NOT NULL CHECK (length(btrim(name)) > 0),
            currency varchar(3) NOT NULL CHECK (currency ~ '^[A-Z]{3}$'),
            timezone varchar(80) NOT NULL,
            opening_balance numeric(18, 2) NOT NULL,
            opening_date date NOT NULL,
            ai_enabled boolean NOT NULL DEFAULT false,
            ai_daily_limit integer NOT NULL DEFAULT 30 CHECK (ai_daily_limit BETWEEN 0 AND 1000),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("""
        CREATE TABLE finance.memberships (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            org_id uuid NOT NULL REFERENCES finance.organizations(id) ON DELETE CASCADE,
            user_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE RESTRICT,
            role varchar(10) NOT NULL CHECK (role IN ('owner', 'member', 'viewer')),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (org_id, user_id)
        )
    """)
    op.execute("CREATE INDEX memberships_user_idx ON finance.memberships (user_id, org_id)")
    op.execute("""
        CREATE TABLE finance.categories (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            org_id uuid NOT NULL REFERENCES finance.organizations(id) ON DELETE CASCADE,
            name varchar(100) NOT NULL CHECK (length(btrim(name)) > 0),
            type varchar(7) NOT NULL CHECK (type IN ('income', 'expense')),
            archived_at timestamptz,
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (org_id, id)
        )
    """)
    op.execute("""
        CREATE UNIQUE INDEX categories_org_type_normalized_name_idx
        ON finance.categories (org_id, type, lower(btrim(name)))
    """)
    op.execute("REVOKE ALL ON ALL TABLES IN SCHEMA finance FROM PUBLIC, anon, authenticated, service_role")
    op.execute("GRANT USAGE ON SCHEMA finance TO financeai_app")
    op.execute("GRANT SELECT, INSERT, UPDATE ON finance.profiles, finance.organizations TO financeai_app")
    op.execute("GRANT SELECT, INSERT ON finance.memberships TO financeai_app")
    op.execute("GRANT INSERT ON finance.categories TO financeai_app")


def downgrade() -> None:
    op.execute("DROP TABLE finance.categories, finance.memberships, finance.organizations, finance.profiles")
    op.execute("DROP SCHEMA finance")
