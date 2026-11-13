CLAIM_RECEIPT_JOB = """
WITH ready AS (
    SELECT id FROM finance.jobs
    WHERE kind = 'receipt_prepare' AND attempts < 3
      AND ((status = 'queued' AND run_after <= now()) OR (status = 'running' AND lease_until <= now()))
    ORDER BY run_after, id LIMIT 1 FOR UPDATE SKIP LOCKED
)
UPDATE finance.jobs j
SET status='running', attempts=j.attempts+1, lease_until=now()+interval '60 seconds',
    lease_token=gen_random_uuid(), updated_at=now()
FROM ready WHERE j.id=ready.id
RETURNING j.id,j.org_id,j.entity_id,j.created_by,j.attempts,j.lease_token
"""

EXPIRE_RECEIPT_JOBS = """
WITH expired AS (
    UPDATE finance.jobs
    SET status='failed', lease_until=NULL, lease_token=NULL, last_error_code='lease_expired', updated_at=now()
    WHERE kind='receipt_prepare' AND status='running' AND attempts=3 AND lease_until<=now()
    RETURNING org_id,entity_id
)
UPDATE finance.receipts r SET status='failed',failure_code='lease_expired',updated_at=now()
FROM expired WHERE r.org_id=expired.org_id AND r.id=expired.entity_id AND r.status='queued'
"""

FINISH_RECEIPT_JOB = """
WITH finished AS (
    UPDATE finance.jobs
    SET status=:job_status, lease_until=NULL, lease_token=NULL,
        run_after=now()+CAST(:wait AS integer)*interval '1 second',
        last_error_code=:error, updated_at=now()
    WHERE id=:id AND status='running' AND lease_token=:lease_token AND lease_until>now()
    RETURNING org_id,entity_id
)
UPDATE finance.receipts r SET status=:receipt_status,failure_code=:receipt_error,updated_at=now()
FROM finished WHERE r.org_id=finished.org_id AND r.id=finished.entity_id AND r.status='queued'
"""
