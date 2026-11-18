from decimal import Decimal, InvalidOperation
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session


def reserve_run(database: Session, org_id: UUID, user_id: UUID, kind: str, model: str) -> UUID:
    try:
        return database.execute(text(
            "SELECT finance.reserve_ai_run(:org,:user,:kind,:model)"
        ), {"org": org_id, "user": user_id, "kind": kind, "model": model}).scalar_one()
    except DBAPIError as error:
        status = {"P7101": 403, "P7102": 429}.get(getattr(error.orig, "sqlstate", None))
        if status is None:
            raise
        raise HTTPException(status, error.orig.diag.message_primary) from error


def _tokens(value) -> int | None:
    return value if type(value) is int and 0 <= value <= 2_147_483_647 else None


def _cost(value) -> Decimal | None:
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    return amount if amount.is_finite() and 0 <= amount < 10**10 else None


def finish_run(database: Session, org_id: UUID, run_id: UUID, usage: dict, error: str | None = None) -> None:
    database.execute(text("""
        UPDATE finance.ai_runs SET status=:status,input_tokens=:input,output_tokens=:output,
            cost=:cost,error_code=:error,completed_at=now()
        WHERE org_id=:org AND id=:id AND status='running'
    """), {"org": org_id, "id": run_id, "status": "failed" if error else "succeeded",
           "input": _tokens(usage.get("prompt_tokens")), "output": _tokens(usage.get("completion_tokens")),
           "cost": _cost(usage.get("cost")), "error": error})
