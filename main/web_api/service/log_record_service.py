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
from web_api.crud.overview_crud import project_names
from web_api.service import admin_service
from web_api.utils.errors import NotFoundError


def _project_name_map(db: Session, rows: list[LogRecord]) -> dict[str, str]:
    """Batch lookup project_id -> project name for the rows (one query, no per-row lookup)."""
    ids = {r.project_id for r in rows if r.project_id}
    if not ids:
        return {}
    return project_names(db, project_ids=ids)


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
    content_regex: bool = False,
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
        content_regex=content_regex,
    )
    names = _project_name_map(db, rows)
    return [to_out(r, project_name=names.get(r.project_id)) for r in rows], total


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



def to_out(row: LogRecord, *, truncate: bool = True, project_name: str | None = None) -> dict:
    """ORM -> output dict. When truncate=True, content is kept only as a preview.

    project_name is the resolved project display name (join-free: fetched in batch by the caller).
    """
    content = row.content or ""
    if truncate and len(content) > PREVIEW_LEN:
        content = content[:PREVIEW_LEN]
    return {
        "id": row.id,
        "project_id": row.project_id,
        "project_name": project_name,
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


# Integrated view default cap and hard ceiling for the user-adjustable limit.
INTEGRATED_DEFAULT = 5000
INTEGRATED_MAX = 50000


def list_integrated(
    db: Session,
    admin: Admin,
    *,
    project_id: str | None = None,
    level: str | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    filename: str | None = None,
    content: str | None = None,
    content_regex: bool = False,
    limit: int = INTEGRATED_DEFAULT,
) -> dict:
    """Integrated view: return up to `limit` matched logs (full content) plus the distinct file list.

    Same filters and permission narrowing as the list endpoint, but unpaginated (time-ascending so the
    timeline reads top-to-bottom). `total` is the true hit count; `truncated` flags when the limit clipped it.
    """
    limit = max(1, min(int(limit), INTEGRATED_MAX))
    visible = admin_service.visible_project_ids(db, admin)
    if project_id:
        admin_service.ensure_project_readable(admin, project_id)
    rows, total = list_records(
        db,
        skip=0,
        limit=limit,
        project_id=project_id,
        project_ids=visible,
        level=level,
        start_time=start_time,
        end_time=end_time,
        filename=filename,
        content=content,
        content_regex=content_regex,
    )
    rows = sorted(rows, key=lambda r: (r.timestamp, r.id))
    names = _project_name_map(db, rows)
    items = [to_out(r, truncate=False, project_name=names.get(r.project_id)) for r in rows]
    files = sorted({r.filename for r in rows if r.filename})
    return {
        "total": total,
        "truncated": total > limit,
        "limit": limit,
        "files": files,
        "items": items,
    }
