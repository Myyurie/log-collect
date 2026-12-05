# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Notification record CRUD: store send results + rate-limit queries.

The notification table is a MergeTree (append-only) with no UPDATE:
after sending completes, a single terminal-state row is inserted (status=sent/failed); no two-phase pending.
Rate limiting only counts status='sent'; failures do not occupy the frequency window and are retried automatically next round.
"""

from datetime import datetime

from sqlalchemy.orm import Session

from models.notification import Notification


def create(db: Session, obj_in: dict) -> Notification:
    obj = Notification(**obj_in)
    db.add(obj)
    db.commit()
    return obj


def get_last_sent_at(
    db: Session,
    *,
    config_id: str,
    project_id: str,
    error_key: str = "",
    not_before: datetime | None = None,
) -> datetime | None:
    """Get the most recent successful notification time for this dimension.

    error_key empty string = project-level summary dimension; a concrete key = error-level dimension; the two never cross.
    not_before is pushed down into WHERE to avoid scanning old partitions.
    """
    stmt = db.query(Notification).filter(
        Notification.config_id == config_id,
        Notification.project_id == project_id,
        Notification.error_key == error_key,
        Notification.status == "sent",
    )
    if not_before is not None:
        stmt = stmt.filter(Notification.created_at >= not_before)
    obj = stmt.order_by(Notification.created_at.desc()).first()
    return obj.created_at if obj else None


def list_recent(db: Session, *, limit: int = 100) -> list[Notification]:
    """Recent notification records (for troubleshooting)."""
    return (
        db.query(Notification)
        .order_by(Notification.created_at.desc())
        .limit(limit)
        .all()
    )
