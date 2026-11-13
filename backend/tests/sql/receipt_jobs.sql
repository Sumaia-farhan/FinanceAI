SET LOCAL ROLE financeai_app;
INSERT INTO finance.receipts (id,org_id,object_key,mime_type,bytes,sha256,uploaded_by)
VALUES ('40000000-0000-4000-8000-000000000001','10000000-0000-4000-8000-000000000004',
        'test/private','image/png',20,repeat('a',64),'00000000-0000-4000-8000-000000000004');
INSERT INTO finance.jobs (org_id,kind,entity_id,created_by)
VALUES ('10000000-0000-4000-8000-000000000004','receipt_prepare','40000000-0000-4000-8000-000000000001',
        '00000000-0000-4000-8000-000000000004');
DO $$
BEGIN
    BEGIN
        INSERT INTO finance.jobs (org_id,kind,entity_id,created_by)
        SELECT org_id,kind,entity_id,created_by FROM finance.jobs WHERE kind='receipt_prepare';
        RAISE EXCEPTION 'Duplicate active job was accepted';
    EXCEPTION WHEN unique_violation THEN NULL;
    END;
END $$;
