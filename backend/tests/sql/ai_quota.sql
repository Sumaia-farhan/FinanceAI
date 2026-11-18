SET LOCAL ROLE financeai_app;
INSERT INTO finance.memberships (org_id,user_id,role)
VALUES ('10000000-0000-4000-8000-000000000004','00000000-0000-4000-8000-000000000004','owner');
DO $quota$
DECLARE
    workspace constant uuid := '10000000-0000-4000-8000-000000000004';
    actor constant uuid := '00000000-0000-4000-8000-000000000004';
BEGIN
    BEGIN
        PERFORM finance.reserve_ai_run(workspace,actor,'chat','approved/model');
        RAISE EXCEPTION 'Disabled AI reserved a run';
    EXCEPTION WHEN SQLSTATE 'P7101' THEN NULL;
    END;
    UPDATE finance.organizations SET ai_enabled=true,ai_daily_limit=1 WHERE id=workspace;
    PERFORM finance.reserve_ai_run(workspace,actor,'chat','approved/model');
    BEGIN
        PERFORM finance.reserve_ai_run(workspace,actor,'chat','approved/model');
        RAISE EXCEPTION 'Daily quota was exceeded';
    EXCEPTION WHEN SQLSTATE 'P7102' THEN NULL;
    END;
END $quota$;
RESET ROLE;
