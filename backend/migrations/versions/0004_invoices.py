"""Add tenant-scoped draft invoices, line items, and database issuance guards."""

from alembic import op

revision = "0004_invoices"
down_revision = "0003_monthly_budgets"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE finance.invoice_counters (
            org_id uuid PRIMARY KEY REFERENCES finance.organizations(id),
            last_number bigint NOT NULL CHECK (last_number > 0)
        )
    """)
    op.execute("""
        CREATE TABLE finance.invoices (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            org_id uuid NOT NULL,
            invoice_no varchar(30) NOT NULL,
            customer_name varchar(150) NOT NULL CHECK (length(btrim(customer_name)) > 0),
            customer_email varchar(254),
            issued_on date,
            due_on date NOT NULL,
            currency varchar(3) NOT NULL,
            status varchar(6) NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'issued', 'void')),
            total numeric(18, 2) NOT NULL CHECK (total >= 0 AND total <> 'NaN'::numeric),
            notes varchar(1000),
            created_by uuid NOT NULL REFERENCES auth.users(id),
            create_key varchar(128),
            create_hash varchar(64),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (org_id, id),
            UNIQUE (org_id, invoice_no),
            UNIQUE (org_id, created_by, create_key),
            CHECK ((create_key IS NULL) = (create_hash IS NULL)),
            CHECK (status <> 'draft' OR issued_on IS NULL),
            CHECK (status <> 'issued' OR (issued_on IS NOT NULL AND due_on >= issued_on)),
            FOREIGN KEY (org_id, currency) REFERENCES finance.organizations(id, currency)
        )
    """)
    op.execute("""
        CREATE TABLE finance.invoice_items (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            org_id uuid NOT NULL,
            invoice_id uuid NOT NULL,
            position integer NOT NULL CHECK (position BETWEEN 1 AND 100),
            description varchar(300) NOT NULL CHECK (length(btrim(description)) > 0),
            quantity numeric(12, 3) NOT NULL CHECK (quantity > 0 AND quantity <> 'NaN'::numeric),
            unit_price numeric(18, 2) NOT NULL CHECK (unit_price >= 0 AND unit_price <> 'NaN'::numeric),
            line_total numeric(18, 2) GENERATED ALWAYS AS (round(quantity * unit_price, 2)) STORED,
            UNIQUE (invoice_id, position),
            FOREIGN KEY (org_id, invoice_id) REFERENCES finance.invoices(org_id, id)
        )
    """)
    op.execute("CREATE INDEX invoices_org_due_idx ON finance.invoices (org_id, due_on)")
    op.execute("""
        CREATE FUNCTION finance.guard_invoice_workflow() RETURNS trigger
        LANGUAGE plpgsql AS $$
        DECLARE
            item_count bigint;
            item_total numeric;
        BEGIN
            IF TG_OP = 'INSERT' THEN
                IF NEW.status <> 'draft' THEN
                    RAISE check_violation USING MESSAGE = 'An invoice must start as a draft';
                END IF;
                RETURN NEW;
            END IF;
            IF (NEW.org_id, NEW.id, NEW.invoice_no, NEW.currency, NEW.created_by)
                IS DISTINCT FROM (OLD.org_id, OLD.id, OLD.invoice_no, OLD.currency, OLD.created_by) THEN
                RAISE check_violation USING MESSAGE = 'Invoice identity is immutable';
            END IF;
            IF OLD.status <> 'draft' THEN
                IF (NEW.customer_name, NEW.customer_email, NEW.due_on, NEW.issued_on, NEW.total, NEW.notes)
                    IS DISTINCT FROM
                    (OLD.customer_name, OLD.customer_email, OLD.due_on, OLD.issued_on, OLD.total, OLD.notes)
                    OR (NEW.status <> OLD.status AND NOT (OLD.status = 'issued' AND NEW.status = 'void')) THEN
                    RAISE check_violation USING MESSAGE = 'An issued or voided invoice is frozen';
                END IF;
            ELSIF NEW.status = 'issued' THEN
                SELECT count(*), sum(line_total) INTO item_count, item_total
                FROM finance.invoice_items WHERE org_id = OLD.org_id AND invoice_id = OLD.id;
                IF item_count = 0 OR item_total IS DISTINCT FROM NEW.total THEN
                    RAISE check_violation USING MESSAGE = 'Invoice total must match its line items';
                END IF;
            END IF;
            RETURN NEW;
        END;
        $$
    """)
    op.execute("""
        CREATE FUNCTION finance.guard_invoice_items() RETURNS trigger
        LANGUAGE plpgsql AS $$
        DECLARE
            target_invoice uuid;
            target_org uuid;
            invoice_status text;
        BEGIN
            IF TG_OP = 'UPDATE' THEN
                IF (NEW.org_id, NEW.invoice_id) IS DISTINCT FROM (OLD.org_id, OLD.invoice_id) THEN
                    RAISE check_violation USING MESSAGE = 'An invoice line cannot move to another invoice';
                END IF;
            END IF;
            IF TG_OP = 'DELETE' THEN
                target_invoice := OLD.invoice_id;
                target_org := OLD.org_id;
            ELSE
                target_invoice := NEW.invoice_id;
                target_org := NEW.org_id;
            END IF;
            SELECT status INTO invoice_status FROM finance.invoices
            WHERE id = target_invoice AND org_id = target_org FOR UPDATE;
            IF NOT FOUND THEN
                RAISE foreign_key_violation USING MESSAGE = 'Invoice is outside this workspace';
            END IF;
            IF invoice_status <> 'draft' THEN
                RAISE check_violation USING MESSAGE = 'Only draft invoice lines can change';
            END IF;
            IF TG_OP = 'DELETE' THEN
                RETURN OLD;
            END IF;
            RETURN NEW;
        END;
        $$
    """)
    op.execute("""
        CREATE TRIGGER invoice_workflow_guard BEFORE INSERT OR UPDATE ON finance.invoices
        FOR EACH ROW EXECUTE FUNCTION finance.guard_invoice_workflow()
    """)
    op.execute("""
        CREATE TRIGGER invoice_items_guard BEFORE INSERT OR UPDATE OR DELETE ON finance.invoice_items
        FOR EACH ROW EXECUTE FUNCTION finance.guard_invoice_items()
    """)
    op.execute("""
        REVOKE ALL ON finance.invoices, finance.invoice_items, finance.invoice_counters
        FROM PUBLIC, anon, authenticated, service_role
    """)
    op.execute("GRANT SELECT, INSERT, UPDATE ON finance.invoices, finance.invoice_counters TO financeai_app")
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON finance.invoice_items TO financeai_app")


def downgrade() -> None:
    op.execute("DROP TABLE finance.invoice_items, finance.invoices, finance.invoice_counters")
    op.execute("DROP FUNCTION finance.guard_invoice_items(), finance.guard_invoice_workflow()")
