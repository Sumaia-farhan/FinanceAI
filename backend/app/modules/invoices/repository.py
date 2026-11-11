from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Numeric, Uuid, and_, column, delete, func, or_, select, text, update
from sqlalchemy.orm import Session

from app.modules.invoices.models import Invoice, InvoiceItem
from app.modules.invoices.schemas import InvoiceFilters, ItemInput, PaymentView
from app.modules.invoices.calculation import parse_quantity, parse_unit_price
from app.shared.money import format_amount


def reserve_number(database: Session, org_id: UUID) -> int:
    return database.execute(text("""
        INSERT INTO finance.invoice_counters (org_id, last_number) VALUES (:org_id, 1)
        ON CONFLICT (org_id) DO UPDATE SET last_number = finance.invoice_counters.last_number + 1
        RETURNING last_number
    """), {"org_id": org_id}).scalar_one()


def find_by_create_key(database: Session, org_id: UUID, user_id: UUID, key: str) -> Invoice | None:
    return database.scalar(select(Invoice).where(
        Invoice.org_id == org_id, Invoice.created_by == user_id, Invoice.create_key == key,
    ))


def find_invoice(
    database: Session, org_id: UUID, invoice_id: UUID, *, lock: bool = False,
) -> Invoice | None:
    statement = select(Invoice).where(Invoice.org_id == org_id, Invoice.id == invoice_id)
    return database.scalar(statement.with_for_update() if lock else statement)


def read_detail(
    database: Session, org_id: UUID, invoice_id: UUID,
) -> tuple[Invoice, list[InvoiceItem]] | None:
    statement = select(Invoice, InvoiceItem).outerjoin(
        InvoiceItem, and_(InvoiceItem.org_id == Invoice.org_id, InvoiceItem.invoice_id == Invoice.id),
    ).where(Invoice.org_id == org_id, Invoice.id == invoice_id).order_by(InvoiceItem.position)
    rows = database.execute(statement).all()
    if not rows:
        return None
    return rows[0][0], [item for _, item in rows if item is not None]


def insert_draft(database: Session, fields: dict) -> Invoice:
    invoice = Invoice(**fields)
    database.add(invoice)
    database.flush()
    return invoice


def update_invoice(database: Session, org_id: UUID, invoice_id: UUID, fields: dict) -> Invoice:
    statement = (
        update(Invoice).where(Invoice.org_id == org_id, Invoice.id == invoice_id)
        .values(**fields).returning(Invoice)
    )
    return database.scalars(statement, execution_options={"populate_existing": True}).one()


def replace_items(database: Session, org_id: UUID, invoice_id: UUID, items: list[ItemInput]) -> None:
    database.execute(delete(InvoiceItem).where(
        InvoiceItem.org_id == org_id, InvoiceItem.invoice_id == invoice_id,
    ))
    database.add_all(InvoiceItem(
        org_id=org_id, invoice_id=invoice_id, position=position,
        description=item.description, quantity=parse_quantity(item.quantity),
        unit_price=parse_unit_price(item.unit_price),
    ) for position, item in enumerate(items, start=1))
    database.flush()


def list_invoices(
    database: Session, org_id: UUID, filters: InvoiceFilters, today: date,
) -> tuple[list[tuple[Invoice, Decimal]], int]:
    paid = text("""
        SELECT p.invoice_id, sum(p.amount) AS paid
        FROM finance.invoice_payments p
        JOIN finance.transactions t ON t.org_id = p.org_id AND t.id = p.transaction_id
        WHERE p.org_id = :org_id AND t.status = 'posted'
        GROUP BY p.invoice_id
    """).bindparams(org_id=org_id).columns(column("invoice_id", Uuid), column("paid", Numeric)).subquery()
    paid_amount = func.coalesce(paid.c.paid, Decimal("0.00"))
    joined = Invoice.__table__.outerjoin(paid, paid.c.invoice_id == Invoice.id)
    conditions = [Invoice.org_id == org_id]
    if filters.status is not None:
        conditions.append(Invoice.status == filters.status)
    if filters.q is not None:
        conditions.append(or_(
            Invoice.invoice_no.icontains(filters.q, autoescape=True),
            Invoice.customer_name.icontains(filters.q, autoescape=True),
        ))
    if filters.from_date is not None:
        conditions.append(Invoice.due_on >= filters.from_date)
    if filters.to_date is not None:
        conditions.append(Invoice.due_on <= filters.to_date)
    if filters.overdue is not None:
        overdue = and_(Invoice.status == "issued", Invoice.due_on < today, Invoice.total > paid_amount)
        conditions.append(overdue if filters.overdue else ~overdue)
    total = database.scalar(select(func.count()).select_from(joined).where(*conditions))
    statement = (
        select(Invoice, paid_amount).select_from(joined).where(*conditions)
        .order_by(Invoice.created_at.desc(), Invoice.id.desc())
        .offset((filters.page - 1) * filters.limit).limit(filters.limit)
    )
    return [(row, amount) for row, amount in database.execute(statement)], total or 0

def list_payments(database: Session, org_id: UUID, invoice_id: UUID) -> list[PaymentView]:
    rows = database.execute(text("""
        SELECT p.id, p.transaction_id, p.paid_on, p.amount, p.reference, t.status
        FROM finance.invoice_payments p
        JOIN finance.transactions t ON t.org_id = p.org_id AND t.id = p.transaction_id
        WHERE p.org_id = :org_id AND p.invoice_id = :invoice_id
        ORDER BY p.paid_on, p.created_at, p.id
    """), {"org_id": org_id, "invoice_id": invoice_id}).mappings()
    return [PaymentView.model_validate({**row, "amount": format_amount(row["amount"])}) for row in rows]
