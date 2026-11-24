SET LOCAL ROLE financeai_app;
DO $release$
DECLARE
    workspace constant uuid := '10000000-0000-4000-8000-000000000004';
    receipt constant uuid := '40000000-0000-4000-8000-000000000001';
    foreign_workspace constant uuid := '10000000-0000-4000-8000-000000000005';
    actor constant uuid := '00000000-0000-4000-8000-000000000004';
    ledger uuid;
    report uuid;
BEGIN
    SELECT id INTO STRICT report FROM finance.reports WHERE org_id=workspace;
    UPDATE finance.reports SET status='pending' WHERE id=report;
    UPDATE finance.reports SET status='ready',narrative='Cash inflow exceeded recorded spending.' WHERE id=report;
    IF NOT EXISTS (SELECT 1 FROM finance.reports WHERE id=report AND metrics->>'net_cash'='8.89') THEN
        RAISE EXCEPTION 'Narrative update altered the verified financial snapshot';
    END IF;
    BEGIN
        UPDATE finance.receipts SET status='approved' WHERE id=receipt;
        RAISE EXCEPTION 'Approval without a ledger transaction was accepted';
    EXCEPTION WHEN check_violation THEN NULL;
    END;
    INSERT INTO finance.transactions (org_id,type,amount,currency,occurred_on,description,source,created_by)
    VALUES (foreign_workspace,'expense',1.00,'USD','2026-04-01','Foreign receipt','receipt',actor)
    RETURNING id INTO ledger;
    BEGIN
        UPDATE finance.receipts SET status='approved',transaction_id=ledger WHERE id=receipt;
        RAISE EXCEPTION 'Cross-workspace receipt approval was accepted';
    EXCEPTION WHEN foreign_key_violation THEN NULL;
    END;
    INSERT INTO finance.transactions (org_id,type,amount,currency,occurred_on,description,source,created_by)
    VALUES (workspace,'expense',1.00,'USD','2026-04-01','Receipt approval','receipt',actor)
    RETURNING id INTO ledger;
    UPDATE finance.receipts SET status='approved',transaction_id=ledger,reviewed_by=actor,reviewed_at=now()
        WHERE id=receipt AND org_id=workspace;
    IF NOT EXISTS (SELECT 1 FROM finance.receipts WHERE org_id=workspace AND id=receipt AND transaction_id=ledger) THEN
        RAISE EXCEPTION 'Receipt was not linked to its posted expense';
    END IF;
END $release$;
RESET ROLE;
