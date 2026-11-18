from uuid import UUID

from fastapi import APIRouter, Request
from pydantic import BaseModel
from sqlalchemy import text

from app.ai.openrouter import OpenRouter
from app.api.responses import Response
from app.database.session import Database
from app.modules.auth.security import CurrentIdentity
from app.modules.organizations.service import require_membership

router = APIRouter(prefix="/organizations/{org_id}/ai", tags=["AI"])


class AiStatus(BaseModel):
    enabled: bool
    configured: bool
    daily_limit: int
    used: int


@router.get("/status")
def ai_status(org_id: UUID, identity: CurrentIdentity, database: Database, request: Request) -> Response[AiStatus]:
    require_membership(database, org_id, identity.user_id)
    row = database.execute(text("""
        SELECT o.ai_enabled AS enabled,o.ai_daily_limit AS daily_limit,
          (SELECT count(*) FROM finance.ai_runs r WHERE r.org_id=o.id
           AND r.usage_day=(now() AT TIME ZONE o.timezone)::date) AS used
        FROM finance.organizations o WHERE o.id=:org
    """), {"org": org_id}).mappings().one()
    return Response(data=AiStatus(
        **row, configured=OpenRouter(request.app.state.settings, request.app.state.auth_client).configured(),
    ))
