SET LOCAL ROLE financeai_app;

DO $$
DECLARE
    workspace constant uuid := '10000000-0000-4000-8000-000000000004';
    outsider constant uuid := '10000000-0000-4000-8000-000000000005';
    actor constant uuid := '00000000-0000-4000-8000-000000000004';
    invoice constant uuid := '30000000-0000-4000-8000-000000000001';
    ledger_rows bigint;
BEGIN
    SELECT count(*) INTO ledger_rows FROM finance.transactions WHERE org_id = workspace;
    INSERT INTO finance.invoices (id, org_id, invoice_no, customer_name, due_on, currency, total, created_by)
    VALUES (invoice, workspace, 'INV-000001', 'Invoice fixture', '2026-04-30', 'USD', 0.01, actor);

    BEGIN
        UPDATE finance.invoices SET status = 'issued', issued_on = '2026-04-01' WHERE id = invoice;
        RAISE EXCEPTION 'An invoice without lines must not issue';
    EXCEPTION WHEN check_violation THEN NULL;
    END;

    BEGIN
        INSERT INTO finance.invoice_items (org_id, invoice_id, position, description, quantity, unit_price)
        VALUES (outsider, invoice, 1, 'Other workspace', 1, 1);
        RAISE EXCEPTION 'Cross-workspace invoice line must be rejected';
    EXCEPTION WHEN foreign_key_violation THEN NULL;
    END;

    BEGIN
        INSERT INTO finance.invoice_items (org_id, invoice_id, position, description, quantity, unit_price)
        VALUES (workspace, invoice, 1, 'Zero quantity', 0, 1);
        RAISE EXCEPTION 'Zero quantity must be rejected';
    EXCEPTION WHEN check_violation THEN NULL;
    END;

    BEGIN
        INSERT INTO finance.invoice_items (org_id, invoice_id, position, description, quantity, unit_price)
        VALUES (workspace, invoice, 1, 'Negative price', 1, -1);
        RAISE EXCEPTION 'Negative price must be rejected';
    EXCEPTION WHEN check_violation THEN NULL;
    END;

    INSERT INTO finance.invoice_items (org_id, invoice_id, position, description, quantity, unit_price)
    VALUES (workspace, invoice, 1, 'Half cent A', 0.005, 1.00),
           (workspace, invoice, 2, 'Half cent B', 0.005, 1.00);

    IF (SELECT sum(line_total) FROM finance.invoice_items WHERE invoice_id = invoice)
        IS DISTINCT FROM 0.02::numeric THEN
        RAISE EXCEPTION 'An invoice must sum the cent-rounded line values';
    END IF;

    BEGIN
        UPDATE finance.invoices SET status = 'issued', issued_on = '2026-04-01' WHERE id = invoice;
        RAISE EXCEPTION 'A mismatching total must block issuance';
    EXCEPTION WHEN check_violation THEN NULL;
    END;

    UPDATE finance.invoices SET total = 0.02 WHERE id = invoice;

    BEGIN
        UPDATE finance.invoices SET status = 'issued', issued_on = '2026-05-01' WHERE id = invoice;
        RAISE EXCEPTION 'The issue date cannot follow the due date';
    EXCEPTION WHEN check_violation THEN NULL;
    END;

    UPDATE finance.invoices SET status = 'issued', issued_on = '2026-04-01' WHERE id = invoice;

    IF NOT EXISTS (SELECT 1 FROM finance.invoices
                   WHERE id = invoice AND status = 'issued' AND issued_on = '2026-04-01' AND total = 0.02) THEN
        RAISE EXCEPTION 'Valid draft must enter the issued state with its exact total';
    END IF;

    BEGIN
        UPDATE finance.invoices SET total = 5 WHERE id = invoice;
        RAISE EXCEPTION 'An issued invoice snapshot must not change';
    EXCEPTION WHEN check_violation THEN NULL;
    END;

    BEGIN
        UPDATE finance.invoices SET status = 'draft', issued_on = NULL WHERE id = invoice;
        RAISE EXCEPTION 'An issued invoice must not reopen as a draft';
    EXCEPTION WHEN check_violation THEN NULL;
    END;

    BEGIN
        DELETE FROM finance.invoice_items WHERE invoice_id = invoice;
        RAISE EXCEPTION 'Issued invoice lines cannot be deleted';
    EXCEPTION WHEN check_violation THEN NULL;
    END;

    IF (SELECT count(*) FROM finance.transactions WHERE org_id = workspace) <> ledger_rows THEN
        RAISE EXCEPTION 'Issuance must not post an income transaction';
    END IF;
END $$;
RESET ROLE;
