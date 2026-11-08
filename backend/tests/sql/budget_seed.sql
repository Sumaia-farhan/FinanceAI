SET LOCAL ROLE financeai_app;

INSERT INTO finance.categories (id, org_id, name, type) VALUES
    ('20000000-0000-4000-8000-000000000006', '10000000-0000-4000-8000-000000000004', 'Below threshold', 'expense'),
    ('20000000-0000-4000-8000-000000000007', '10000000-0000-4000-8000-000000000004', 'At warning', 'expense'),
    ('20000000-0000-4000-8000-000000000008', '10000000-0000-4000-8000-000000000004', 'At limit', 'expense'),
    ('20000000-0000-4000-8000-000000000009', '10000000-0000-4000-8000-000000000004', 'Above limit', 'expense'),
    ('20000000-0000-4000-8000-000000000010', '10000000-0000-4000-8000-000000000005', 'Other workspace', 'expense');

INSERT INTO finance.budgets (org_id, category_id, month, limit_amount, created_by)
SELECT org_id, id, DATE '2026-04-01', 10, '00000000-0000-4000-8000-000000000004'
FROM finance.categories
WHERE id BETWEEN '20000000-0000-4000-8000-000000000006' AND '20000000-0000-4000-8000-000000000010';

INSERT INTO finance.transactions (
    org_id, type, amount, currency, occurred_on, category_id, description, created_by
)
SELECT c.org_id, 'expense', s.amount, 'USD', s.day, c.id, 'Budget fixture',
       '00000000-0000-4000-8000-000000000004'
FROM (VALUES
    ('20000000-0000-4000-8000-000000000006'::uuid, 7.99, DATE '2026-04-01'),
    ('20000000-0000-4000-8000-000000000007'::uuid, 8.00, DATE '2026-04-01'),
    ('20000000-0000-4000-8000-000000000008'::uuid, 10.00, DATE '2026-04-30'),
    ('20000000-0000-4000-8000-000000000009'::uuid, 12.01, DATE '2026-04-30'),
    ('20000000-0000-4000-8000-000000000006'::uuid, 2.00, DATE '2026-03-31'),
    ('20000000-0000-4000-8000-000000000006'::uuid, 2.00, DATE '2026-05-01'),
    ('20000000-0000-4000-8000-000000000010'::uuid, 100.00, DATE '2026-04-01')
) AS s(category_id, amount, day)
JOIN finance.categories AS c ON c.id = s.category_id;

INSERT INTO finance.transactions (
    org_id, type, amount, currency, occurred_on, category_id, description, created_by, status,
    voided_at, voided_by, void_reason
)
VALUES (
    '10000000-0000-4000-8000-000000000004', 'expense', 50, 'USD', '2026-04-20',
    '20000000-0000-4000-8000-000000000006', 'Voided budget expense', '00000000-0000-4000-8000-000000000004',
    'void', now(), '00000000-0000-4000-8000-000000000004', 'Duplicate'
);
