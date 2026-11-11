from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, Query

from app.api.responses import Response
from app.database.session import Database
from app.modules.auth.security import CurrentIdentity
from app.modules.invoices import service
from app.modules.invoices.schemas import DraftInput, DraftUpdate, InvoiceDetail, InvoiceFilters, InvoiceSummary, PaymentInput, VoidInput
from app.modules.transactions.schemas import Pagination

router = APIRouter(prefix="/organizations/{org_id}/invoices", tags=["invoices"])


class InvoicePage(Response[list[InvoiceSummary]]):
    meta: Pagination


@router.get("")
def list_invoices(
    org_id: UUID, identity: CurrentIdentity, database: Database,
    filters: Annotated[InvoiceFilters, Query()],
) -> InvoicePage:
    invoices, meta = service.list_invoices(database, org_id, identity.user_id, filters)
    return InvoicePage(data=invoices, meta=meta)


@router.post("", status_code=201)
def create_draft(
    org_id: UUID, payload: DraftInput, identity: CurrentIdentity, database: Database,
    idempotency_key: Annotated[
        str | None, Header(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_.:-]+$"),
    ] = None,
) -> Response[InvoiceDetail]:
    return Response(data=service.create_draft(database, org_id, identity.user_id, payload, idempotency_key))


@router.get("/{invoice_id}")
def read_invoice(
    org_id: UUID, invoice_id: UUID, identity: CurrentIdentity, database: Database,
) -> Response[InvoiceDetail]:
    return Response(data=service.read_invoice(database, org_id, identity.user_id, invoice_id))


@router.patch("/{invoice_id}")
def edit_draft(
    org_id: UUID, invoice_id: UUID, payload: DraftUpdate, identity: CurrentIdentity, database: Database,
) -> Response[InvoiceDetail]:
    return Response(data=service.edit_draft(database, org_id, identity.user_id, invoice_id, payload))


@router.post("/{invoice_id}/issue")
def issue_draft(
    org_id: UUID, invoice_id: UUID, identity: CurrentIdentity, database: Database,
) -> Response[InvoiceDetail]:
    return Response(data=service.issue_draft(database, org_id, identity.user_id, invoice_id))


@router.post("/{invoice_id}/payments", status_code=201)
def record_payment(
    org_id: UUID, invoice_id: UUID, payload: PaymentInput, identity: CurrentIdentity, database: Database,
    idempotency_key: Annotated[str, Header(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_.:-]+$")],
) -> Response[InvoiceDetail]:
    return Response(data=service.record_payment(
        database, org_id, identity.user_id, invoice_id, payload, idempotency_key,
    ))


@router.post("/{invoice_id}/payments/{payment_id}/void")
def void_payment(
    org_id: UUID, invoice_id: UUID, payment_id: UUID, payload: VoidInput,
    identity: CurrentIdentity, database: Database,
) -> Response[InvoiceDetail]:
    return Response(data=service.void_payment(
        database, org_id, identity.user_id, invoice_id, payment_id, payload,
    ))


@router.post("/{invoice_id}/void")
def void_invoice(
    org_id: UUID, invoice_id: UUID, payload: VoidInput, identity: CurrentIdentity, database: Database,
) -> Response[InvoiceDetail]:
    return Response(data=service.void_invoice(database, org_id, identity.user_id, invoice_id, payload))
