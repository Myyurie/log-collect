# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Home overview route: a single endpoint returns all home page data (the frontend polls every 20 seconds).

Read-only, login is enough, no operation log. Splitting into multiple endpoints would make the frontend send 5+ requests per refresh,
while all metrics come from the same database round-trip window; combining into one endpoint is more efficient.

Log-type metrics are narrowed by the current administrator's visible projects, and the server-side cache is also sharded by visible project set
(see overview_service.get_overview).
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from web_api.api.deps import get_current_admin, get_db
from web_api.schemas.common import ResponseModel
from web_api.schemas.overview import OverviewOut
from web_api.service import overview_service

router = APIRouter(prefix="/overview", tags=["Overview"])


@router.get("", summary="Overview (KPI + storage + trend + activity, filtered by permission)")
def get_overview(
    db: Session = Depends(get_db),
    current: object = Depends(get_current_admin),
) -> ResponseModel:
    """The server applies a short-TTL cache to the result; the frontend just polls at a fixed interval, no self-throttling needed."""
    data = overview_service.get_overview(db, current)
    return ResponseModel(data=OverviewOut.model_validate(data))
