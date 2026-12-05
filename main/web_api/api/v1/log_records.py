# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Log record routes: list (multi-condition filtering) and detail.

Read-only, login is enough, but results are narrowed by the current administrator's visible projects (none projects are equivalent to nonexistent).
Does not write operation logs.
"""

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from web_api.api.deps import get_current_admin, get_db
from web_api.schemas.common import PageData, ResponseModel
from web_api.schemas.log_record import LogRecordOut
from web_api.service import log_record_service

router = APIRouter(prefix="/log-records", tags=["Log Records"])


@router.get("", summary="Log list (filtered by permission)")
def list_logs(
    skip: int = 0,
    limit: int = Query(default=20, ge=1, le=200),
    project_id: str | None = None,
    level: str | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    filename: str | None = None,
    content: str | None = None,
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    """filename supports `*` (any length) and `?` (single character) wildcards; content does literal contains matching."""
    rows, total = log_record_service.list_logs(
        db,
        current,
        skip=skip,
        limit=limit,
        project_id=project_id,
        level=level,
        start_time=start_time,
        end_time=end_time,
        filename=filename,
        content=content,
    )
    items = [LogRecordOut.model_validate(r) for r in rows]
    return ResponseModel(
        data=PageData[LogRecordOut](items=items, total=total, skip=skip, limit=limit)
    )


@router.get("/{record_id}", summary="Log detail (full text, must be visible)")
def get_log(
    record_id: str,
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    row = log_record_service.get_visible(db, current, record_id)
    return ResponseModel(data=LogRecordOut.model_validate(log_record_service.to_out(row, truncate=False)))
