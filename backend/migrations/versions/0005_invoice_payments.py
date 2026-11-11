"""Link recorded payments to posted income and serialize payment and void operations."""

from alembic import op

revision = "0005_invoice_payments"
down_revision = "0004_invoices"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE finance.invoices ADD COLUMN void_reason varchar(300),
        ADD COLUMN voided_at timestamptz, ADD COLUMN voided_by uuid REFERENCES auth.users(id),
        ADD CONSTRAINT invoices_void_metadata CHECK (
          (status <> 'void' AND void_reason IS NULL AND voided_at IS NULL AND voided_by IS NULL)
          OR (status = 'void' AND length(btrim(void_reason)) > 0 AND void_reason IS NOT NULL
              AND voided_at IS NOT NULL AND voided_by IS NOT NULL)
        )
    """)
    op.execute("""
        CREATE TABLE finance.invoice_payments (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            org_id uuid NOT NULL,
            invoice_id uuid NOT NULL,
            transaction_id uuid NOT NULL UNIQUE,
            paid_on date NOT NULL,
            amount numeric(18,2) NOT NULL CHECK (amount > 0 AND amount <> 'NaN'::numeric),
            reference varchar(150),
            created_by uuid NOT NULL REFERENCES auth.users(id),
            idempotency_key varchar(128) NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            FOREIGN KEY (org_id, invoice_id) REFERENCES finance.invoices(org_id, id),
            FOREIGN KEY (org_id, transaction_id) REFERENCES finance.transactions(org_id, id),
            UNIQUE (org_id, idempotency_key)
        )
    """)
    op.execute("CREATE INDEX invoice_payments_org_invoice_idx ON finance.invoice_payments (org_id, invoice_id)")
    op.execute("REVOKE ALL ON finance.invoice_payments FROM PUBLIC, anon, authenticated, service_role")
    op.execute("GRANT SELECT, INSERT ON finance.invoice_payments TO financeai_app")
    op.execute("""
        CREATE FUNCTION finance.record_invoice_payment(
            v_org uuid, v_invoice uuid, v_user uuid, v_date date, v_amount numeric,
            v_reference text, v_key text
        ) RETURNS uuid LANGUAGE plpgsql AS $$
        DECLARE
            saved finance.invoice_payments%ROWTYPE;
            invoice finance.invoices%ROWTYPE;
            posted_amount numeric;
            ledger_id uuid;
            payment_id uuid;
            workspace_date date;
        BEGIN
            PERFORM pg_advisory_xact_lock(hashtextextended(v_org::text || ':' || v_key, 0));
            SELECT * INTO invoice FROM finance.invoices
                WHERE org_id = v_org AND id = v_invoice FOR UPDATE;
            IF NOT FOUND THEN
                RAISE SQLSTATE 'P7001' USING MESSAGE = 'Invoice not found.';
            END IF;
            SELECT * INTO saved FROM finance.invoice_payments
                WHERE org_id = v_org AND idempotency_key = v_key;
            IF FOUND THEN
                IF (saved.invoice_id, saved.created_by, saved.paid_on, saved.amount, saved.reference)
                      IS DISTINCT FROM (v_invoice, v_user, v_date, v_amount, v_reference) THEN
                    RAISE SQLSTATE 'P7002' USING MESSAGE = 'The payment key was already used.';
                END IF;
                RETURN saved.id;
            END IF;
            IF invoice.status <> 'issued' THEN
                RAISE SQLSTATE 'P7002' USING MESSAGE = 'Only issued invoices accept payments.';
            END IF;
            SELECT (now() AT TIME ZONE o.timezone)::date INTO workspace_date
              FROM finance.organizations o WHERE o.id = v_org;
            IF v_date < invoice.issued_on OR v_date > workspace_date OR EXISTS (
                SELECT 1 FROM finance.organizations o WHERE o.id = v_org AND v_date < o.opening_date
            ) THEN
                RAISE SQLSTATE 'P7003' USING MESSAGE = 'Payment date must be between issuance and today and on or after opening.';
            END IF;
            IF v_amount IS NULL OR v_amount <= 0 OR v_amount = 'NaN'::numeric OR scale(v_amount) > 2 THEN
                RAISE SQLSTATE 'P7003' USING MESSAGE = 'Use a positive amount with at most two decimal places.';
            END IF;
            SELECT COALESCE(sum(p.amount), 0) INTO posted_amount
              FROM finance.invoice_payments p JOIN finance.transactions t
                ON t.org_id = p.org_id AND t.id = p.transaction_id
              WHERE p.org_id = v_org AND p.invoice_id = v_invoice AND t.status = 'posted';
            IF posted_amount + v_amount > invoice.total THEN
                RAISE SQLSTATE 'P7002' USING MESSAGE = 'Payment exceeds the outstanding balance.';
            END IF;
            INSERT INTO finance.transactions
                (org_id, type, amount, currency, occurred_on, description, merchant, source, created_by)
            VALUES (v_org, 'income', v_amount, invoice.currency, v_date,
                    'Payment for ' || invoice.invoice_no, invoice.customer_name, 'invoice_payment', v_user)
            RETURNING id INTO ledger_id;
            INSERT INTO finance.invoice_payments
                (org_id, invoice_id, transaction_id, paid_on, amount, reference, created_by, idempotency_key)
            VALUES (v_org, v_invoice, ledger_id, v_date, v_amount, v_reference, v_user, v_key)
            RETURNING id INTO payment_id;
            RETURN payment_id;
        END;
        $$
    """)
    op.execute("""
        CREATE FUNCTION finance.void_invoice_payment(
            v_org uuid, v_invoice uuid, v_payment uuid, v_user uuid, v_reason text
        ) RETURNS uuid LANGUAGE plpgsql AS $$
        DECLARE
            ledger_id uuid;
            ledger_status text;
        BEGIN
            PERFORM 1 FROM finance.invoices WHERE org_id = v_org AND id = v_invoice FOR UPDATE;
            IF NOT FOUND THEN
                RAISE SQLSTATE 'P7001' USING MESSAGE = 'Invoice not found.';
            END IF;
            SELECT t.id, t.status INTO ledger_id, ledger_status
              FROM finance.invoice_payments p JOIN finance.transactions t
                ON t.org_id = p.org_id AND t.id = p.transaction_id
              WHERE p.org_id = v_org AND p.invoice_id = v_invoice AND p.id = v_payment;
            IF NOT FOUND THEN
                RAISE SQLSTATE 'P7001' USING MESSAGE = 'Payment not found.';
            END IF;
            IF ledger_status = 'posted' THEN
                UPDATE finance.transactions SET status = 'void', updated_at = now(),
                    voided_at = now(), voided_by = v_user, void_reason = v_reason
                WHERE org_id = v_org AND id = ledger_id;
            END IF;
            RETURN v_payment;
        END;
        $$
    """)
    op.execute("""
        CREATE FUNCTION finance.void_invoice(
            v_org uuid, v_invoice uuid, v_user uuid, v_reason text
        ) RETURNS uuid LANGUAGE plpgsql AS $$
        DECLARE
            invoice_status text;
        BEGIN
            SELECT status INTO invoice_status FROM finance.invoices
                WHERE org_id = v_org AND id = v_invoice FOR UPDATE;
            IF NOT FOUND THEN
                RAISE SQLSTATE 'P7001' USING MESSAGE = 'Invoice not found.';
            END IF;
            IF invoice_status = 'void' THEN
                RETURN v_invoice;
            END IF;
            IF EXISTS (
                SELECT 1 FROM finance.invoice_payments p JOIN finance.transactions t
                  ON t.org_id = p.org_id AND t.id = p.transaction_id
                WHERE p.org_id = v_org AND p.invoice_id = v_invoice AND t.status = 'posted'
            ) THEN
                RAISE SQLSTATE 'P7002' USING MESSAGE = 'Void active payments before voiding the invoice.';
            END IF;
            UPDATE finance.invoices SET status = 'void', updated_at = now(),
                voided_at = now(), voided_by = v_user, void_reason = v_reason
            WHERE org_id = v_org AND id = v_invoice;
            RETURN v_invoice;
        END;
        $$
    """)
    for signature in (
        "record_invoice_payment(uuid,uuid,uuid,date,numeric,text,text)",
        "void_invoice_payment(uuid,uuid,uuid,uuid,text)",
        "void_invoice(uuid,uuid,uuid,text)",
    ):
        op.execute(f"REVOKE EXECUTE ON FUNCTION finance.{signature} FROM PUBLIC")
        op.execute(f"GRANT EXECUTE ON FUNCTION finance.{signature} TO financeai_app")


def downgrade() -> None:
    op.execute("DROP FUNCTION finance.record_invoice_payment(uuid,uuid,uuid,date,numeric,text,text)")
    op.execute("DROP FUNCTION finance.void_invoice_payment(uuid,uuid,uuid,uuid,text)")
    op.execute("DROP FUNCTION finance.void_invoice(uuid,uuid,uuid,text)")
    op.execute("DROP TABLE finance.invoice_payments")
    op.execute("ALTER TABLE finance.invoices DROP CONSTRAINT invoices_void_metadata, "
               "DROP COLUMN void_reason, DROP COLUMN voided_at, DROP COLUMN voided_by")
