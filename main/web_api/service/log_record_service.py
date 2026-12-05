# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Log record business: list query (truncated content preview) and detail.

The read path is narrowed by permission: only logs under projects visible to the current administrator are returned. The visible project set is
given by admin_service.visible_project_ids; a global super is all projects.
"""

from datetime import datetime

from sqlalchemy.orm import Session

from models.admin import Admin
from models.log_record import LogRecord

from web_api.crud.log_record_crud import PREVIEW_LEN, get as crud_get, list_records
from web_api.service import admin_service
from web_api.utils.errors import NotFoundError


def list_logs(
    db: Session,
    admin: Admin,
    *,
    skip: int = 0,
    limit: int = 20,
    project_id: str | None = None,
    level: str | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    filename: str | None = None,
    content: str | None = None,
) -> tuple[list[dict], int]:
    visible = admin_service.visible_project_ids(db, admin)
    # If a project is specified, first confirm it is visible; otherwise 404 (same as "project not found", not revealing existence)
    if project_id:
        admin_service.ensure_project_readable(admin, project_id)
    rows, total = list_records(
        db,
        skip=skip,
        limit=limit,
        project_id=project_id,
        project_ids=visible,
        level=level,
        start_time=start_time,
        end_time=end_time,
        filename=filename,
        content=content,
    )
    return [to_out(r) for r in rows], total


def get(db: Session, record_id: str) -> LogRecord:
    row = crud_get(db, record_id)
    if row is None:
        raise NotFoundError("error.not_found.log_record")
    return row


def get_visible(db: Session, admin: Admin, record_id: str) -> LogRecord:
    """Detail: existence and visibility checked together; invisible is handled as 404."""
    row = get(db, record_id)
    admin_service.ensure_project_readable(admin, row.project_id)
    return row



def to_out(row: LogRecord, *, truncate: bool = True) -> dict:
    """ORM -> output dict. When truncate=True, content is kept only as a preview."""
    content = row.content or ""
    if truncate and len(content) > PREVIEW_LEN:
        content = content[:PREVIEW_LEN]
    return {
        "id": row.id,
        "project_id": row.project_id,
        "file_id": row.file_id,
        "rule_id": row.rule_id,
        "classification_id": row.classification_id,
        "timestamp": row.timestamp,
        "collected_at": row.collected_at,
        "level": row.level,
        "level_value": row.level_value,
        "content": content,
        "message": row.message,
        "filename": row.filename,
        "extra": row.extra,
    }
