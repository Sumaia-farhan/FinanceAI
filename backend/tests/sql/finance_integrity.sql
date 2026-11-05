INSERT INTO auth.users (id) VALUES
    ('00000000-0000-4000-8000-000000000001');
INSERT INTO finance.organizations (id, name, currency, timezone, opening_balance, opening_date)
VALUES
    ('10000000-0000-4000-8000-000000000001', 'Workspace One', 'USD', 'UTC', 0, '2026-01-01'),
    ('10000000-0000-4000-8000-000000000002', 'Workspace Two', 'EUR', 'UTC', 0, '2026-01-01');

SET LOCAL ROLE financeai_app;

INSERT INTO finance.categories (id, org_id, name, type) VALUES
    ('20000000-0000-4000-8000-000000000001', '10000000-0000-4000-8000-000000000001', 'Sales', 'income'),
    ('20000000-0000-4000-8000-000000000002', '10000000-0000-4000-8000-000000000002', 'Sales', 'income');

INSERT INTO finance.transactions (
    org_id, type, amount, currency, occurred_on, category_id, description, created_by
) VALUES
    ('10000000-0000-4000-8000-000000000001', 'income', 0.10, 'USD', '2026-01-02',
     '20000000-0000-4000-8000-000000000001', 'First', '00000000-0000-4000-8000-000000000001'),
    ('10000000-0000-4000-8000-000000000001', 'income', 0.20, 'USD', '2026-01-02',
     '20000000-0000-4000-8000-000000000001', 'Second', '00000000-0000-4000-8000-000000000001');

DO $$
DECLARE
    org_one constant uuid := '10000000-0000-4000-8000-000000000001';
    own_category constant uuid := '20000000-0000-4000-8000-000000000001';
    other_category constant uuid := '20000000-0000-4000-8000-000000000002';
    actor constant uuid := '00000000-0000-4000-8000-000000000001';
BEGIN
    IF (SELECT sum(amount) FROM finance.transactions
        WHERE org_id = org_one AND status = 'posted') IS DISTINCT FROM 0.30::numeric THEN
        RAISE EXCEPTION 'Cent amounts must sum to exactly 0.30';
    END IF;

    BEGIN
        INSERT INTO finance.transactions
            (org_id, type, amount, currency, occurred_on, category_id, description, created_by)
        VALUES (org_one, 'income', 1.00, 'USD', '2026-01-02', other_category, 'Foreign category', actor);
        RAISE EXCEPTION 'Cross-tenant categories must be rejected';
    EXCEPTION WHEN foreign_key_violation THEN NULL;
    END;

    BEGIN
        INSERT INTO finance.transactions
            (org_id, type, amount, currency, occurred_on, category_id, description, created_by)
        VALUES (org_one, 'expense', 1.00, 'USD', '2026-01-02', own_category, 'Wrong category type', actor);
        RAISE EXCEPTION 'Category type mismatch must be rejected';
    EXCEPTION WHEN foreign_key_violation THEN NULL;
    END;

    BEGIN
        INSERT INTO finance.transactions
            (org_id, type, amount, currency, occurred_on, description, created_by)
        VALUES (org_one, 'income', 1.00, 'EUR', '2026-01-02', 'Wrong currency', actor);
        RAISE EXCEPTION 'Mixed currencies must be rejected';
    EXCEPTION WHEN foreign_key_violation THEN NULL;
    END;

    BEGIN
        INSERT INTO finance.transactions
            (org_id, type, amount, currency, occurred_on, description, created_by)
        VALUES (org_one, 'income', 'NaN', 'USD', '2026-01-02', 'Non-finite amount', actor);
        RAISE EXCEPTION 'NaN amounts must be rejected';
    EXCEPTION WHEN check_violation THEN NULL;
    END;

    UPDATE finance.transactions
    SET status = 'void', voided_at = now(), voided_by = actor, void_reason = 'Correction'
    WHERE org_id = org_one AND description = 'First';

    IF (SELECT sum(amount) FROM finance.transactions
        WHERE org_id = org_one AND status = 'posted') IS DISTINCT FROM 0.20::numeric THEN
        RAISE EXCEPTION 'Posted total must exclude voided rows';
    END IF;

    BEGIN
        DELETE FROM finance.transactions WHERE org_id = org_one;
        RAISE EXCEPTION 'Runtime role must not hard-delete transactions';
    EXCEPTION WHEN insufficient_privilege THEN NULL;
    END;
END $$;

RESET ROLE;
SET LOCAL ROLE authenticated;
DO $$
BEGIN
    BEGIN
        PERFORM 1 FROM finance.transactions;
        RAISE EXCEPTION 'Authenticated browser role must not read finance records directly';
    EXCEPTION WHEN insufficient_privilege THEN NULL;
    END;
END $$;
RESET ROLE;
