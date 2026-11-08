from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, Query
from fastapi.responses import Response as CsvResponse

from app.api.responses import Response
from app.database.session import Database
from app.modules.auth.security import CurrentIdentity
from app.modules.transactions import service
from app.modules.transactions.schemas import (
    Pagination, TransactionCreate, TransactionFilters, TransactionUpdate,
    TransactionView, TransactionVoid,
)

router = APIRouter(prefix="/organizations/{org_id}/transactions", tags=["transactions"])


class TransactionPage(Response[list[TransactionView]]):
    meta: Pagination


@router.get("")
def list_transactions(
    org_id: UUID, identity: CurrentIdentity, database: Database,
    filters: Annotated[TransactionFilters, Query()],
) -> TransactionPage:
    data, meta = service.list_transactions(database, org_id, identity.user_id, filters)
    return TransactionPage(data=data, meta=meta)


@router.post("", status_code=201)
def create_transaction(
    org_id: UUID, payload: TransactionCreate, identity: CurrentIdentity, database: Database,
    idempotency_key: Annotated[
        str | None, Header(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_.:-]+$"),
    ] = None,
) -> Response[TransactionView]:
    return Response(data=service.create_transaction(
        database, org_id, identity.user_id, payload, idempotency_key,
    ))


@router.get("/export", response_class=CsvResponse)
def export_csv(
    org_id: UUID, identity: CurrentIdentity, database: Database,
    filters: Annotated[TransactionFilters, Query()],
) -> CsvResponse:
    return CsvResponse(
        content=service.export_transactions(database, org_id, identity.user_id, filters),
        media_type="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="financeai-transactions.csv"',
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/{tx_id}")
def get_transaction(
    org_id: UUID, tx_id: UUID, identity: CurrentIdentity, database: Database,
) -> Response[TransactionView]:
    return Response(data=service.read_transaction(database, org_id, identity.user_id, tx_id))


@router.patch("/{tx_id}")
def update_transaction(
    org_id: UUID, tx_id: UUID, payload: TransactionUpdate, identity: CurrentIdentity,
    database: Database,
) -> Response[TransactionView]:
    return Response(data=service.edit_transaction(database, org_id, identity.user_id, tx_id, payload))


@router.post("/{tx_id}/void")
def void_transaction(
    org_id: UUID, tx_id: UUID, payload: TransactionVoid, identity: CurrentIdentity, database: Database,
) -> Response[TransactionView]:
    return Response(data=service.void_transaction(
        database, org_id, identity.user_id, tx_id, payload.reason,
    ))
