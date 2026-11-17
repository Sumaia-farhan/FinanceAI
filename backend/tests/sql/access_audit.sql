SET LOCAL ROLE financeai_app;
SELECT set_config('finance.actor_id','00000000-0000-4000-8000-000000000004',true);
INSERT INTO finance.invitations (org_id,email,role,token_hash,invited_by,expires_at)
VALUES ('10000000-0000-4000-8000-000000000004','member@example.test','viewer',repeat('c',64),
        '00000000-0000-4000-8000-000000000004',now()+interval '1 day');
DO $access$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM finance.audit_logs WHERE entity_type='invitations' AND action='insert'
                   AND change_summary->>'role'='viewer' AND NOT change_summary ? 'token_hash') THEN
        RAISE EXCEPTION 'Invitation did not produce a redacted audit event';
    END IF;
    BEGIN
        DELETE FROM finance.audit_logs;
        RAISE EXCEPTION 'Runtime role can delete audit history';
    EXCEPTION WHEN insufficient_privilege THEN NULL;
    END;
END $access$;
SELECT set_config('finance.actor_id','',true);
RESET ROLE;
