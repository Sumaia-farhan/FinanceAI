SET LOCAL ROLE financeai_app;
INSERT INTO finance.reports (org_id,from_date,to_date,kind,metrics,created_by)
SELECT '10000000-0000-4000-8000-000000000004','2026-01-15','2026-03-10','custom',
       jsonb_build_object('income',income::text,'net_cash',net_cash::text),
       '00000000-0000-4000-8000-000000000004'
FROM dashboard_months;
DO $report$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM finance.reports WHERE metrics->>'net_cash'='8.89') THEN
        RAISE EXCEPTION 'Seeded cash result was not preserved in the report snapshot';
    END IF;
    BEGIN
        UPDATE finance.reports SET metrics='{}'::jsonb;
        RAISE EXCEPTION 'Runtime role changed a stored report snapshot';
    EXCEPTION WHEN insufficient_privilege THEN NULL;
    END;
END $report$;
RESET ROLE;
