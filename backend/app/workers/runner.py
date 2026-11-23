import logging
from hashlib import sha256
from time import sleep

import httpx
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.ai.openrouter import OpenRouter
from app.core.config import Settings
from app.integrations.storage import PrivateStorage, StorageError
from app.workers.ai_jobs import run_ai_job
from app.workers.queries import CLAIM_RECEIPT_JOB, EXPIRE_RECEIPT_JOBS, FINISH_RECEIPT_JOB

logger = logging.getLogger(__name__)


def run_once(sessions, storage: PrivateStorage) -> bool:
    with sessions.begin() as database:
        database.execute(text(EXPIRE_RECEIPT_JOBS))
        job = database.execute(text(CLAIM_RECEIPT_JOB)).mappings().first()
    if job is None:
        return False

    with sessions() as database:
        receipt = database.execute(text("""
            SELECT r.object_key,r.sha256,r.bytes
            FROM finance.receipts r
            JOIN finance.memberships m ON m.org_id=r.org_id AND m.user_id=:created_by
            WHERE r.org_id=:org_id AND r.id=:entity_id AND r.status='queued'
              AND m.role IN ('owner','member')
        """), dict(job)).mappings().first()

    failure = None
    retryable = False
    if receipt is None:
        failure = "receipt_or_membership_unavailable"
    else:
        try:
            blob = storage.download(receipt["object_key"])
            if len(blob) != receipt["bytes"] or sha256(blob).hexdigest() != receipt["sha256"]:
                failure = "stored_image_mismatch"
        except StorageError as error:
            retryable = error.retryable
            failure = "storage_unavailable"

    queued = bool(failure and retryable and job["attempts"] < 3)
    with sessions.begin() as database:
        database.execute(text(FINISH_RECEIPT_JOB), {
            "id": job["id"], "lease_token": job["lease_token"],
            "job_status": "queued" if queued else "failed" if failure else "done",
            "receipt_status": "queued" if queued else "failed" if failure else "review",
            "error": failure, "receipt_error": None if queued else failure,
            "wait": 15 * 2 ** (job["attempts"] - 1) if queued else 0,
        })
    return True


def main() -> None:
    settings = Settings()
    if not settings.database_url or not settings.supabase_url or not settings.supabase_secret_key:
        raise RuntimeError("Configure database and private Supabase storage before starting the worker.")
    engine = create_engine(settings.database_url, pool_pre_ping=True)
    sessions = sessionmaker(engine)
    try:
        with httpx.Client(timeout=10.0) as client:
            storage = PrivateStorage(settings, client)
            provider = OpenRouter(settings, client)
            while True:
                try:
                    prepared = run_once(sessions, storage)
                    ai_processed = run_ai_job(sessions, storage, provider)
                    if not prepared and not ai_processed:
                        sleep(2)
                except Exception:
                    logger.exception("Receipt worker encountered an unexpected error.")
                    sleep(5)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
