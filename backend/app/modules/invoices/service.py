import json
from datetime import UTC, date, datetime
from decimal import Decimal
from hashlib import sha256
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.modules.invoices import repository
from app.modules.invoices.models import Invoice, InvoiceItem
from app.modules.invoices.schemas import (
    DraftInput, DraftUpdate, InvoiceDetail, InvoiceFilters, InvoiceSummary, ItemView, PaymentInput,
    VoidInput, total_for_items,
)
from app.modules.organizations.models import Organization
from app.modules.organizations.service import require_membership
from app.modules.transactions.schemas import Pagination
from app.shared.money import format_amount, parse_positive_amount


def _organization_day(organization: Organization) -> date:
    return datetime.now(ZoneInfo(organization.timezone)).date()


def _summary(invoice: Invoice, today: date, paid: Decimal) -> InvoiceSummary:
    outstanding = invoice.total - paid if invoice.status == "issued" else Decimal("0.00")
    return InvoiceSummary(
        id=invoice.id, invoice_no=invoice.invoice_no, customer_name=invoice.customer_name,
        customer_email=invoice.customer_email, issued_on=invoice.issued_on, due_on=invoice.due_on,
        currency=invoice.currency, status=invoice.status, total=format_amount(invoice.total),
        paid=format_amount(paid), outstanding=format_amount(outstanding),
        overdue=outstanding > 0 and invoice.due_on < today,
    )


def _detail(database: Session, org_id: UUID, invoice_id: UUID, today: date) -> InvoiceDetail:
    result = repository.read_detail(database, org_id, invoice_id)
    if result is None:
        raise HTTPException(404, "Invoice not found.")
    invoice, items = result
    payments = repository.list_payments(database, org_id, invoice_id)
    paid = sum((Decimal(payment.amount) for payment in payments if payment.status == "posted"), Decimal("0.00"))
    return InvoiceDetail(**_summary(invoice, today, paid).model_dump(), notes=invoice.notes,
                         items=[_item_view(item) for item in items], payments=payments)


def _item_view(item: InvoiceItem) -> ItemView:
    return ItemView(
        id=item.id, position=item.position, description=item.description,
        quantity=f"{item.quantity:.3f}", unit_price=format_amount(item.unit_price),
        line_total=format_amount(item.line_total),
    )


def _locked_invoice(database: Session, org_id: UUID, invoice_id: UUID) -> Invoice:
    invoice = repository.find_invoice(database, org_id, invoice_id, lock=True)
    if invoice is None:
        raise HTTPException(404, "Invoice not found.")
    return invoice


def list_invoices(
    database: Session, org_id: UUID, user_id: UUID, filters: InvoiceFilters,
) -> tuple[list[InvoiceSummary], Pagination]:
    require_membership(database, org_id, user_id)
    today = _organization_day(database.get_one(Organization, org_id))
    invoices, total = repository.list_invoices(database, org_id, filters, today)
    return [_summary(invoice, today, paid) for invoice, paid in invoices], Pagination(
        page=filters.page, limit=filters.limit, total=total,
    )


def read_invoice(database: Session, org_id: UUID, user_id: UUID, invoice_id: UUID) -> InvoiceDetail:
    require_membership(database, org_id, user_id)
    today = _organization_day(database.get_one(Organization, org_id))
    return _detail(database, org_id, invoice_id, today)


def _check_replay(
    database: Session, org_id: UUID, user_id: UUID, key: str, digest: str, today: date,
) -> InvoiceDetail | None:
    invoice = repository.find_by_create_key(database, org_id, user_id, key)
    if invoice is None:
        return None
    if invoice.create_hash != digest:
        raise HTTPException(409, "This idempotency key was already used with different invoice data.")
    return _detail(database, org_id, invoice.id, today)


def create_draft(
    database: Session, org_id: UUID, user_id: UUID, payload: DraftInput, key: str | None,
) -> InvoiceDetail:
    fields = payload.model_dump(mode="python", exclude={"items"})
    digest = sha256(json.dumps(payload.model_dump(mode="json"), sort_keys=True).encode()).hexdigest()
    with database.begin():
        require_membership(database, org_id, user_id, roles=("owner", "member"))
        organization = database.get_one(Organization, org_id)
        today = _organization_day(organization)
        if key is not None:
            existing = _check_replay(database, org_id, user_id, key, digest, today)
            if existing is not None:
                return existing
        # Reserving a number serializes draft creation within this workspace.
        number = repository.reserve_number(database, org_id)
        if key is not None:
            existing = _check_replay(database, org_id, user_id, key, digest, today)
            if existing is not None:
                return existing
        fields.update(
            org_id=org_id, created_by=user_id, currency=organization.currency,
            invoice_no=f"INV-{number:06d}", total=total_for_items(payload.items),
            create_key=key, create_hash=digest if key is not None else None,
        )
        invoice = repository.insert_draft(database, fields)
        repository.replace_items(database, org_id, invoice.id, payload.items)
        return _detail(database, org_id, invoice.id, today)


def edit_draft(
    database: Session, org_id: UUID, user_id: UUID, invoice_id: UUID, payload: DraftUpdate,
) -> InvoiceDetail:
    with database.begin():
        require_membership(database, org_id, user_id, roles=("owner", "member"))
        today = _organization_day(database.get_one(Organization, org_id))
        invoice = _locked_invoice(database, org_id, invoice_id)
        if invoice.status != "draft":
            raise HTTPException(409, "Only a draft invoice can be edited.")
        fields = payload.model_dump(exclude={"items"}, exclude_unset=True)
        if payload.items is not None:
            fields["total"] = total_for_items(payload.items)
            repository.replace_items(database, org_id, invoice_id, payload.items)
        if fields:
            repository.update_invoice(database, org_id, invoice_id, {**fields, "updated_at": datetime.now(UTC)})
        return _detail(database, org_id, invoice_id, today)


def issue_draft(database: Session, org_id: UUID, user_id: UUID, invoice_id: UUID) -> InvoiceDetail:
    with database.begin():
        require_membership(database, org_id, user_id, roles=("owner", "member"))
        today = _organization_day(database.get_one(Organization, org_id))
        invoice = _locked_invoice(database, org_id, invoice_id)
        if invoice.status == "issued":
            return _detail(database, org_id, invoice_id, today)
        if invoice.status != "draft":
            raise HTTPException(409, "Only a draft invoice can be issued.")
        if invoice.due_on < today:
            raise HTTPException(422, "Set the due date to today or later before issuing.")
        repository.update_invoice(database, org_id, invoice_id, {
            "status": "issued", "issued_on": today, "updated_at": datetime.now(UTC),
        })
        return _detail(database, org_id, invoice_id, today)


def record_payment(
    database: Session, org_id: UUID, user_id: UUID, invoice_id: UUID, payload: PaymentInput, key: str,
) -> InvoiceDetail:
    return _run_payment_change(
        database, org_id, user_id, invoice_id,
        "SELECT finance.record_invoice_payment(:org_id,:invoice_id,:user_id,:date,:amount,:reference,:key)",
        {"date": payload.paid_on, "amount": parse_positive_amount(payload.amount),
         "reference": payload.reference, "key": key},
    )


def void_payment(
    database: Session, org_id: UUID, user_id: UUID, invoice_id: UUID, payment_id: UUID, payload: VoidInput,
) -> InvoiceDetail:
    return _run_payment_change(
        database, org_id, user_id, invoice_id,
        "SELECT finance.void_invoice_payment(:org_id,:invoice_id,:payment_id,:user_id,:reason)",
        {"payment_id": payment_id, "reason": payload.reason},
    )


def void_invoice(
    database: Session, org_id: UUID, user_id: UUID, invoice_id: UUID, payload: VoidInput,
) -> InvoiceDetail:
    return _run_payment_change(
        database, org_id, user_id, invoice_id,
        "SELECT finance.void_invoice(:org_id,:invoice_id,:user_id,:reason)", {"reason": payload.reason},
    )


def _run_payment_change(
    database: Session, org_id: UUID, user_id: UUID, invoice_id: UUID,
    statement: str, parameters: dict,
) -> InvoiceDetail:
    try:
        with database.begin():
            require_membership(database, org_id, user_id, roles=("owner", "member"))
            today = _organization_day(database.get_one(Organization, org_id))
            database.execute(text(statement), {
                "org_id": org_id, "invoice_id": invoice_id, "user_id": user_id, **parameters,
            })
            return _detail(database, org_id, invoice_id, today)
    except DBAPIError as error:
        status = {"P7001": 404, "P7002": 409, "P7003": 422}.get(getattr(error.orig, "sqlstate", None))
        if status is None:
            raise
        raise HTTPException(status, error.orig.diag.message_primary) from error
