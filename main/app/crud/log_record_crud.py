# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Log record CRUD: store structured logs, query error aggregates."""

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models.log_record import LogRecord


def create_many(db: Session, objs: list[dict]) -> list[LogRecord]:
    """Batch-insert log records (ClickHouse has no RETURNING, so no refresh)."""
    records = [LogRecord(**data) for data in objs]
    db.add_all(records)
    db.commit()
    return records


def group_error_keys(
    db: Session,
    *,
    project_ids: list[str],
    levels: list[str],
    window_start: datetime,
) -> list:
    """Aggregate logs whose level matches within the time window, grouped by [project, content fingerprint].

    levels is the list of selected level names (debug/info/warn/error); a log is included if its level matches any of them.
    error_key = first 16 chars of the MD5 of content, computed on the ClickHouse side and not stored in the log_record table.
    The window is filtered by collected_at (server clock), unaffected by the timezone of the log's own timestamp.
    Writes and rate-limit queries use the same expression; hex() casing does not affect equality comparison.
    """
    error_key = func.substring(func.hex(func.MD5(LogRecord.content)), 1, 16)
    stmt = (
        select(
            LogRecord.project_id,
            error_key.label("error_key"),
            func.count().label("cnt"),
            func.any(LogRecord.content).label("sample_content"),
            func.max(LogRecord.level_value).label("max_level_value"),
            func.max(LogRecord.collected_at).label("last_time"),
        )
        .where(
            LogRecord.project_id.in_(project_ids),
            LogRecord.level.in_(levels),
            LogRecord.collected_at >= window_start,
        )
        .group_by(LogRecord.project_id, error_key)
    )
    return db.execute(stmt).all()
