DO $$
DECLARE
    overview record;
    only_day record;
    pre_opening record;
BEGIN
    SELECT * INTO STRICT overview FROM dashboard_months;
    IF (overview.currency, overview.income, overview.expenses, overview.net_cash, overview.closing_cash)
        IS DISTINCT FROM ('USD'::varchar, 10.10, 1.21, 8.89, 109.89) THEN
        RAISE EXCEPTION 'Unexpected seeded summary: %', overview;
    END IF;

    IF overview.trends IS DISTINCT FROM '[
      {"period_start":"2026-01-01","income":"0.30","expenses":"0.12"},
      {"period_start":"2026-02-01","income":"0.00","expenses":"0.00"},
      {"period_start":"2026-03-01","income":"9.80","expenses":"1.09"}
    ]'::jsonb THEN
        RAISE EXCEPTION 'Unexpected seeded monthly trend: %', overview.trends;
    END IF;

    IF overview.categories IS DISTINCT FROM '[
      {"category_id":"20000000-0000-4000-8000-000000000004","name":"Office supplies","amount":"1.13"},
      {"category_id":null,"name":"Uncategorized","amount":"0.07"},
      {"category_id":"20000000-0000-4000-8000-000000000005","name":"Shipping","amount":"0.01"}
    ]'::jsonb THEN
        RAISE EXCEPTION 'Unexpected seeded expense breakdown: %', overview.categories;
    END IF;

    SELECT * INTO STRICT only_day FROM dashboard_day;
    IF (only_day.income, only_day.expenses, only_day.closing_cash)
        IS DISTINCT FROM (9.80, 1.09, 109.89)
        OR only_day.trends IS DISTINCT FROM '[{"period_start":"2026-03-10","income":"9.80","expenses":"1.09"}]'::jsonb
        OR only_day.categories IS DISTINCT FROM '[{"category_id":null,"name":"Uncategorized","amount":"9.80"}]'::jsonb THEN
        RAISE EXCEPTION 'Unexpected inclusive single-day result: %', only_day;
    END IF;

    SELECT * INTO STRICT pre_opening FROM dashboard_before_opening;
    IF (pre_opening.income, pre_opening.expenses, pre_opening.net_cash) IS DISTINCT FROM (0.00, 0.00, 0.00)
        OR pre_opening.closing_cash IS NOT NULL OR pre_opening.categories IS DISTINCT FROM '[]'::jsonb THEN
        RAISE EXCEPTION 'Opening cash must not appear before the opening date: %', pre_opening;
    END IF;
END $$;
RESET ROLE;
