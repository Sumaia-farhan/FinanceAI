SET LOCAL ROLE financeai_app;
DO $$
DECLARE
    org constant uuid := '10000000-0000-4000-8000-000000000004';
    other constant uuid := '10000000-0000-4000-8000-000000000005';
    actor constant uuid := '00000000-0000-4000-8000-000000000004';
    invoice_id constant uuid := '30000000-0000-4000-8000-000000000001';
    first uuid;
    second uuid;
BEGIN
    first := finance.record_invoice_payment(org, invoice_id, actor, '2026-04-01', 0.01, NULL, 'day7-first');
    IF first IS DISTINCT FROM finance.record_invoice_payment(
        org, invoice_id, actor, '2026-04-01', 0.01, NULL, 'day7-first'
    ) THEN RAISE EXCEPTION 'An idempotent retry must return the same payment'; END IF;
    BEGIN
        PERFORM finance.record_invoice_payment(org, invoice_id, actor, '2026-04-01', 0.02, NULL, 'overpay');
        RAISE EXCEPTION 'Overpayment accepted';
    EXCEPTION WHEN SQLSTATE 'P7002' THEN NULL;
    END;
    BEGIN
        PERFORM finance.record_invoice_payment(other, invoice_id, actor, '2026-04-01', 0.01, NULL, 'foreign');
        RAISE EXCEPTION 'Other workspace could record an invoice payment';
    EXCEPTION WHEN SQLSTATE 'P7001' THEN NULL;
    END;
    second := finance.record_invoice_payment(org, invoice_id, actor, '2026-04-01', 0.01, 'Final', 'day7-second');
    IF (SELECT sum(t.amount) FROM finance.invoice_payments p JOIN finance.transactions t
        ON t.org_id = p.org_id AND t.id = p.transaction_id
        WHERE p.id IN (first, second) AND t.status = 'posted' AND t.source = 'invoice_payment')
      IS DISTINCT FROM 0.02::numeric THEN RAISE EXCEPTION 'Payments must create posted income exactly once'; END IF;
    BEGIN
        PERFORM finance.void_invoice(org, invoice_id, actor, 'Void too early');
        RAISE EXCEPTION 'Invoice with active payments could be voided';
    EXCEPTION WHEN SQLSTATE 'P7002' THEN NULL;
    END;
    PERFORM finance.void_invoice_payment(org, invoice_id, first, actor, 'Correction');
    PERFORM finance.void_invoice_payment(org, invoice_id, second, actor, 'Correction');
    PERFORM finance.void_invoice(org, invoice_id, actor, 'Cancelled');
    IF NOT EXISTS (SELECT 1 FROM finance.invoices i WHERE i.id = invoice_id AND i.status = 'void') THEN
        RAISE EXCEPTION 'Invoice did not enter the void state';
    END IF;
END $$;
RESET ROLE;
