from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.categories import repository
from app.modules.categories.models import Category
from app.modules.categories.schemas import CategoryCreate, CategoryType, CategoryUpdate, CategoryView
from app.modules.organizations.service import require_membership


def category_for_workspace(
    database: Session, org_id: UUID, category_id: UUID, *, lock: bool = False,
) -> Category:
    category = repository.get_category(database, org_id, category_id, lock=lock)
    if category is None:
        raise HTTPException(404, "Category not found.")
    return category


def list_categories(
    database: Session, org_id: UUID, user_id: UUID, kind: CategoryType | None, archived: bool,
) -> list[CategoryView]:
    require_membership(database, org_id, user_id)
    rows = repository.list_categories(database, org_id, kind, archived)
    return [CategoryView.model_validate(row) for row in rows]


def read_category(database: Session, org_id: UUID, user_id: UUID, category_id: UUID) -> CategoryView:
    require_membership(database, org_id, user_id)
    return CategoryView.model_validate(category_for_workspace(database, org_id, category_id))


def create_category(
    database: Session, org_id: UUID, user_id: UUID, payload: CategoryCreate,
) -> CategoryView:
    try:
        with database.begin():
            require_membership(database, org_id, user_id, roles=("owner", "member"))
            row = repository.create_category(database, org_id, payload.name, payload.type)
            return CategoryView.model_validate(row)
    except IntegrityError as error:
        raise _name_conflict(error) from error


def edit_category(
    database: Session, org_id: UUID, user_id: UUID, category_id: UUID, payload: CategoryUpdate,
) -> CategoryView:
    try:
        with database.begin():
            require_membership(database, org_id, user_id, roles=("owner", "member"))
            row = category_for_workspace(database, org_id, category_id, lock=True)
            changes = {}
            if payload.name is not None and payload.name != row.name:
                changes["name"] = payload.name
            if payload.archived is not None and payload.archived != (row.archived_at is not None):
                changes["archived_at"] = datetime.now(UTC) if payload.archived else None
            if changes:
                changes["updated_at"] = datetime.now(UTC)
                row = repository.update_category(database, org_id, row.id, changes)
            return CategoryView.model_validate(row)
    except IntegrityError as error:
        raise _name_conflict(error) from error


def _name_conflict(error: IntegrityError) -> HTTPException:
    if getattr(getattr(error.orig, "diag", None), "constraint_name", None) != (
        "categories_org_type_normalized_name_idx"
    ):
        raise error
    return HTTPException(409, "A category with this name and type already exists.")
