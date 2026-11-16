import json
from datetime import date, datetime, timedelta
from typing import Annotated, Literal, Self
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response as CsvResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import text

from app.api.responses import Response
from app.database.session import Database
from app.modules.analytics.schemas import DashboardAnalytics
from app.modules.analytics.service import read_analytics
from app.modules.auth.security import CurrentIdentity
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


class ReportPage(Response[list[ReportSummary]]):
    meta: Pagination


def _load_report(database: Database, org_id: UUID, user_id: UUID, report_id: UUID) -> ReportDetail:
    require_membership(database, org_id, user_id)
    row = database.execute(text(
        f"SELECT {FIELDS},metrics,narrative FROM finance.reports WHERE org_id=:org AND id=:id"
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
    org_id: UUID, payload: ReportInput, identity: CurrentIdentity, database: Database,
) -> Response[ReportDetail]:
    with database.begin():
        require_membership(database, org_id, identity.user_id, roles=("owner","member"))
        if payload.include_ai:
            raise HTTPException(422, "AI report narratives are not available yet.")
        metrics = read_analytics(database, org_id, identity.user_id, payload.from_date, payload.to_date)
        row = database.execute(text(
            "INSERT INTO finance.reports (org_id,from_date,to_date,kind,metrics,created_by) "
            "VALUES (:org,:start,:stop,:kind,CAST(:metrics AS jsonb),:actor) "
            f"RETURNING {FIELDS},metrics,narrative"
        ), {
            "org": org_id, "start": payload.from_date, "stop": payload.to_date, "kind": payload.kind,
            "metrics": json.dumps(metrics.model_dump(mode="json")), "actor": identity.user_id,
        }).mappings().one()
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
