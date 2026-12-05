# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Notification config CRUD.

The notification_config table is a ReplacingMergeTree; UPDATE is forbidden.
All changes follow the same pattern: keep the original id, version+1, insert a new row carrying all fields.
The read side uses ORDER BY version DESC to get the latest version (.final() silently no-ops with the current driver).
"""

from datetime import datetime

from sqlalchemy.orm import Session

from models.notification_config import NotificationConfig


def get(db: Session, pk: str) -> NotificationConfig | None:
    """Get the latest version row."""
    return (
        db.query(NotificationConfig)
        .filter(NotificationConfig.id == pk)
        .order_by(NotificationConfig.version.desc())
        .first()
    )


def list_enabled(db: Session) -> list[NotificationConfig]:
    """Get configs with enabled=1 and active=1 among the latest version rows; take the max version when an id has multiple versions.

    Note: enabled/active must be checked **after deduplicating by id and taking the latest version**,
    not filtered with WHERE in SQL first — otherwise the newly written version row for a disable/delete
    (active=0/enabled=0) gets filtered out, the remaining old version row still has active=1, and the
    config is misjudged as enabled and keeps sending notifications.
    """
    rows = (
        db.query(NotificationConfig)
        .order_by(NotificationConfig.id, NotificationConfig.version.desc())
        .all()
    )
    seen: set[str] = set()
    result: list[NotificationConfig] = []
    for row in rows:  # already grouped by id in descending version order; the first seen is the latest version
        if row.id in seen:
            continue
        seen.add(row.id)
        if row.enabled == 1 and row.active == 1:
            result.append(row)
    return result


def create_config(
    db: Session,
    *,
    name: str,
    project_ids: list[str],
    channel_id: str,
    levels: list[str],
    interval_minutes: int = 30,
    dedup_by_error: int = 0,
) -> NotificationConfig:
    obj = NotificationConfig(
        name=name,
        project_ids=project_ids,
        channel_id=channel_id,
        levels=levels,
        interval_minutes=interval_minutes,
        dedup_by_error=dedup_by_error,
        enabled=1,
        active=1,
        version=1,
    )
    db.add(obj)
    db.commit()
    return obj


def update_config(db: Session, obj: NotificationConfig, **changes) -> NotificationConfig:
    """Edit a config: insert a new version row, id unchanged, version+1."""
    fields = {
        "id": obj.id,
        "name": obj.name,
        "project_ids": obj.project_ids,
        "channel_id": obj.channel_id,
        "levels": obj.levels,
        "interval_minutes": obj.interval_minutes,
        "dedup_by_error": obj.dedup_by_error,
        "enabled": obj.enabled,
        "active": obj.active,
        "created_at": obj.created_at,
        "version": (obj.version or 0) + 1,
    }
    fields.update(changes)
    new_obj = NotificationConfig(updated_at=datetime.now(), **fields)
    db.expunge(obj)  # Before adding the new row with the same id to the session, detach the old-version object to avoid a primary-key conflict warning
    db.add(new_obj)
    db.commit()
    return new_obj
