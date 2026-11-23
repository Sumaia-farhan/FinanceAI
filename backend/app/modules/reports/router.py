import json
from datetime import date, datetime, timedelta
from typing import Annotated, Literal, Self
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import Response as CsvResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import text

from app.ai.openrouter import OpenRouter
from app.api.responses import Response
from app.database.session import Database
from app.modules.analytics.schemas import DashboardAnalytics
from app.modules.analytics.service import read_analytics
from app.modules.auth.security import CurrentIdentity
from app.modules.organizations.models import Organization
from app.modules.organizations.service import require_membership
from app.modules.reports.csv_output import export_snapshot
from app.modules.transactions.schemas import Pagination

router = APIRouter(prefix="/organizations/{org_id}/reports", tags=["reports"])
FIELDS = "id,from_date,to_date,kind,status,created_at"


class ReportInput(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    from_date: date = Field(alias="from")
    to_date: date = Field(alias="to")
    kind: Literal["monthly", "custom"] = "custom"
    include_ai: bool = False

    @model_validator(mode="after")
    def validate_period(self) -> Self:
        if not 0 <= (self.to_date - self.from_date).days < 366:
            raise ValueError("Choose a date range of at most 366 inclusive days.")
        if self.kind == "monthly":
            same_month = self.from_date.replace(day=1) == self.to_date.replace(day=1)
            ends_month = self.to_date == date.max or (self.to_date + timedelta(days=1)).day == 1
            if self.from_date.day != 1 or not same_month or not ends_month:
                raise ValueError("A monthly report must cover one full calendar month.")
        return self


class ReportSummary(BaseModel):
    id: UUID
    from_date: date
    to_date: date
    kind: Literal["monthly", "custom"]
    status: str
    created_at: datetime


class ReportDetail(ReportSummary):
    metrics: DashboardAnalytics
    narrative: str | None
    narrative_error: str | None


class ReportPage(Response[list[ReportSummary]]):
    meta: Pagination


def _load_report(database: Database, org_id: UUID, user_id: UUID, report_id: UUID) -> ReportDetail:
    require_membership(database, org_id, user_id)
    row = database.execute(text(
        f"SELECT {FIELDS},metrics,narrative,narrative_error FROM finance.reports WHERE org_id=:org AND id=:id"
    ), {"org": org_id, "id": report_id}).mappings().first()
    if row is None:
        raise HTTPException(404, "Report not found.")
    return ReportDetail.model_validate(row)


@router.get("")
def list_reports(
    org_id: UUID, identity: CurrentIdentity, database: Database,
    page: Annotated[int, Query(ge=1, le=1_000_000)] = 1,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
) -> ReportPage:
    require_membership(database, org_id, identity.user_id)
    params = {"org": org_id, "limit": limit, "offset": (page-1)*limit}
    total = database.execute(text("SELECT count(*) FROM finance.reports WHERE org_id=:org"), params).scalar_one()
    rows = database.execute(text(
        f"SELECT {FIELDS} FROM finance.reports WHERE org_id=:org "
        "ORDER BY created_at DESC,id DESC LIMIT :limit OFFSET :offset"
    ), params).mappings()
    return ReportPage(data=[ReportSummary.model_validate(row) for row in rows],
                      meta=Pagination(page=page, limit=limit, total=total))


@router.post("", status_code=201)
def create_report(
    org_id: UUID, payload: ReportInput, identity: CurrentIdentity, database: Database, request: Request,
) -> Response[ReportDetail]:
    with database.begin():
        require_membership(database, org_id, identity.user_id, roles=("owner","member"))
        if payload.include_ai:
            _check_ai(database, org_id, request)
        metrics = read_analytics(database, org_id, identity.user_id, payload.from_date, payload.to_date)
        row = database.execute(text(
            "INSERT INTO finance.reports (org_id,from_date,to_date,kind,status,metrics,created_by) "
            "VALUES (:org,:start,:stop,:kind,:status,CAST(:metrics AS jsonb),:actor) "
            f"RETURNING {FIELDS},metrics,narrative"
        ), {
            "org": org_id, "start": payload.from_date, "stop": payload.to_date, "kind": payload.kind,
            "metrics": json.dumps(metrics.model_dump(mode="json")), "actor": identity.user_id,
            "status": "pending" if payload.include_ai else "ready",
        }).mappings().one()
        if payload.include_ai:
            _queue_narrative(database, org_id, row["id"], identity.user_id)
        return Response(data=ReportDetail.model_validate(row))


@router.get("/{report_id}")
def get_report(
    org_id: UUID, report_id: UUID, identity: CurrentIdentity, database: Database,
) -> Response[ReportDetail]:
    return Response(data=_load_report(database, org_id, identity.user_id, report_id))


@router.get("/{report_id}/export", response_class=CsvResponse)
def get_export(
    org_id: UUID, report_id: UUID, identity: CurrentIdentity, database: Database,
) -> CsvResponse:
    saved = _load_report(database, org_id, identity.user_id, report_id)
    return CsvResponse(export_snapshot(saved.metrics.model_dump(mode="json")), media_type="text/csv",
                       headers={"Content-Disposition": 'attachment; filename="financeai-report.csv"',
                                "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"})


def _check_ai(database: Database, org_id: UUID, request: Request) -> None:
    if not database.get_one(Organization, org_id).ai_enabled:
        raise HTTPException(403, "AI is disabled for this workspace.")
    if not OpenRouter(request.app.state.settings, request.app.state.auth_client).configured():
        raise HTTPException(503, "Approved AI processing is unavailable.")


def _queue_narrative(database: Database, org_id: UUID, report_id: UUID, user_id: UUID) -> None:
    database.execute(text(
        "INSERT INTO finance.jobs (org_id,kind,entity_id,created_by) "
        "VALUES (:org,'report_narrative',:report,:user)"
    ), {"org": org_id, "report": report_id, "user": user_id})


@router.post("/{report_id}/retry", status_code=202)
def request_narrative(
    org_id: UUID, report_id: UUID, identity: CurrentIdentity, database: Database, request: Request,
) -> Response[ReportDetail]:
    with database.begin():
        require_membership(database, org_id, identity.user_id, roles=("owner","member"))
        parameters = {"org": org_id, "id": report_id}
        row = database.execute(text(
            f"SELECT {FIELDS},metrics,narrative,narrative_error FROM finance.reports "
            "WHERE org_id=:org AND id=:id FOR UPDATE"
        ), parameters).mappings().first()
        if row is None:
            raise HTTPException(404, "Report not found.")
        if row["status"] == "pending" or row["narrative"] is not None:
            raise HTTPException(409, "This report already has a narrative request.")
        _check_ai(database, org_id, request)
        _queue_narrative(database, org_id, report_id, identity.user_id)
        updated = database.execute(text(
            "UPDATE finance.reports SET status='pending',narrative_error=NULL "
            f"WHERE org_id=:org AND id=:id RETURNING {FIELDS},metrics,narrative,narrative_error"
        ), parameters).mappings().one()
        return Response(data=ReportDetail.model_validate(updated))
