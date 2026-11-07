INSERT INTO auth.users (id) VALUES ('00000000-0000-4000-8000-000000000004');

INSERT INTO finance.organizations (id, name, currency, timezone, opening_balance, opening_date)
VALUES
    ('10000000-0000-4000-8000-000000000004', 'Analytics example', 'USD', 'Africa/Nairobi', 100, '2026-01-01'),
    ('10000000-0000-4000-8000-000000000005', 'Other workspace', 'USD', 'UTC', 500, '2026-01-01');

SET LOCAL ROLE financeai_app;

INSERT INTO finance.categories (id, org_id, name, type, archived_at) VALUES
    ('20000000-0000-4000-8000-000000000004', '10000000-0000-4000-8000-000000000004',
     'Office supplies', 'expense', '2026-04-01T00:00:00Z'),
    ('20000000-0000-4000-8000-000000000005', '10000000-0000-4000-8000-000000000004',
     'Shipping', 'expense', NULL);

INSERT INTO finance.transactions (
    org_id, type, amount, currency, occurred_on, category_id, description, created_by
)
SELECT '10000000-0000-4000-8000-000000000004', type, amount, 'USD', day, category, description,
       '00000000-0000-4000-8000-000000000004'
FROM (VALUES
    ('income', 1.10, DATE '2026-01-01', NULL::uuid, 'Opening-period income'),
    ('expense', 0.10, DATE '2026-01-14', NULL::uuid, 'Prior expense'),
    ('income', 0.10, DATE '2026-01-15', NULL::uuid, 'First boundary sale'),
    ('income', 0.20, DATE '2026-01-31', NULL::uuid, 'Second January sale'),
    ('expense', 0.05, DATE '2026-01-15', '20000000-0000-4000-8000-000000000004'::uuid, 'Office expense'),
    ('expense', 0.07, DATE '2026-01-31', NULL::uuid, 'Uncategorized expense'),
    ('income', 9.80, DATE '2026-03-10', NULL::uuid, 'Last boundary sale'),
    ('expense', 1.08, DATE '2026-03-10', '20000000-0000-4000-8000-000000000004'::uuid, 'Historical expense'),
    ('expense', 0.01, DATE '2026-03-10', '20000000-0000-4000-8000-000000000005'::uuid, 'Shipping expense'),
    ('income', 20.00, DATE '2026-03-11', NULL::uuid, 'After the period')
) AS seed(type, amount, day, category, description);

INSERT INTO finance.transactions (
    org_id, type, amount, currency, occurred_on, description, created_by, status, voided_at, voided_by, void_reason
) VALUES (
    '10000000-0000-4000-8000-000000000004', 'expense', 50.00, 'USD', '2026-02-05', 'Voided expense',
    '00000000-0000-4000-8000-000000000004', 'void', now(),
    '00000000-0000-4000-8000-000000000004', 'Duplicate'
);

INSERT INTO finance.transactions (org_id, type, amount, currency, occurred_on, description, created_by)
VALUES ('10000000-0000-4000-8000-000000000005', 'expense', 999.99, 'USD', '2026-02-10',
        'Other organization expense', '00000000-0000-4000-8000-000000000004');

RESET ROLE;
SET LOCAL ROLE financeai_app;
