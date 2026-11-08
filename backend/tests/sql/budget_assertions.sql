DO $$
DECLARE
    mismatch integer;
BEGIN
    SELECT count(*) INTO mismatch FROM (
       (SELECT category_name, spent, remaining, usage_percent, threshold FROM budget_usage
        EXCEPT VALUES ('Below threshold', 7.99, 2.01, 79.90, 'on_track'),
                      ('At warning', 8.00, 2.00, 80.00, 'warning'),
                      ('At limit', 10.00, 0.00, 100.00, 'reached'),
                      ('Above limit', 12.01, -2.01, 120.10, 'reached'))
       UNION ALL
       (VALUES ('Below threshold', 7.99, 2.01, 79.90, 'on_track'),
               ('At warning', 8.00, 2.00, 80.00, 'warning'),
               ('At limit', 10.00, 0.00, 100.00, 'reached'),
               ('Above limit', 12.01, -2.01, 120.10, 'reached')
        EXCEPT SELECT category_name, spent, remaining, usage_percent, threshold FROM budget_usage)
    ) AS differences;
    IF mismatch <> 0 THEN
        RAISE EXCEPTION 'Budget totals, threshold edges or tenant scope did not match seeded expectations';
    END IF;

    BEGIN
        INSERT INTO finance.budgets (org_id, category_id, month, limit_amount, created_by)
        VALUES ('10000000-0000-4000-8000-000000000004', '20000000-0000-4000-8000-000000000006',
                '2026-04-01', 20, '00000000-0000-4000-8000-000000000004');
        RAISE EXCEPTION 'Duplicate category budgets must be rejected';
    EXCEPTION WHEN unique_violation THEN NULL;
    END;

    BEGIN
        INSERT INTO finance.budgets (org_id, category_id, month, limit_amount, created_by)
        VALUES ('10000000-0000-4000-8000-000000000004', '20000000-0000-4000-8000-000000000010',
                '2026-04-01', 20, '00000000-0000-4000-8000-000000000004');
        RAISE EXCEPTION 'Cross-workspace budget category must be rejected';
    EXCEPTION WHEN foreign_key_violation THEN NULL;
    END;
END $$;
RESET ROLE;
