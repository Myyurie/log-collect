# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Notification config business: bind project + channel + levels + frequency. Delete is soft delete (flip enabled).

One config binds only one channel (notification_config.channel_id is a single value);
"same project, multiple channels" = create multiple configs each pointing to a different channel; the throttling dimension includes config_id, so they do not interfere.

Permissions: one config can bind multiple projects, and the judgment rule takes the **strictest**—all bound projects must be visible/writable;
if any project is invisible the config does not appear in the list; if any project is not writable it cannot be modified.
"""

from sqlalchemy.orm import Session

from consts.level_const import LEVEL_VALUES
from models.admin import Admin
from models.notification_config import NotificationConfig

from web_api.crud.notification_channel_crud import channel_crud
from web_api.crud.notification_config_crud import config_crud
from web_api.crud.project_crud import project_crud
from web_api.schemas.notification import ConfigCreate, ConfigUpdate
from web_api.service import admin_service
from web_api.utils.errors import NotFoundError, PermissionDeniedError, WebAPIError

DEFAULT_INTERVAL_MINUTES = 30


def get(db: Session, config_id: str) -> NotificationConfig:
    row = config_crud.get(db, config_id)
    if row is None:
        raise NotFoundError("error.not_found.notification_config")
    return row


def visible_config(db: Session, admin: Admin, config_id: str) -> NotificationConfig:
    """Fetch the config and check visibility: visible only if all bound projects are visible; otherwise 404."""
    row = get(db, config_id)
    allowed = admin_service.visible_project_ids(db, admin)
    if not set(row.project_ids or []).issubset(allowed):
        raise NotFoundError("error.not_found.notification_config")
    return row


def _ensure_writable(db: Session, admin: Admin, project_ids: list[str]) -> None:
    """All bound projects of the config must be writable; reject if any is not."""
    if not project_ids:
        return
    allowed = admin_service.writable_project_ids(db, admin)
    denied = [pid for pid in project_ids if pid not in allowed]
    if denied:
        raise PermissionDeniedError("error.config.project_write_denied", projects=", ".join(denied))


def list_configs(
    db: Session,
    admin: Admin,
    *,
    skip: int = 0,
    limit: int = 20,
    keyword: str | None = None,
    project_id: str | None = None,
    enabled: bool | None = True,
) -> tuple[list[NotificationConfig], int]:
    return config_crud.list(
        db,
        skip=skip,
        limit=limit,
        keyword=keyword,
        project_id=project_id,
        project_ids=admin_service.visible_project_ids(db, admin),
        enabled=enabled,
    )


def set_options(db: Session, admin: Admin) -> dict:
    """Get everything the notification config page needs at once: selectable projects (filtered by permission), selectable channels, log levels."""
    projects, _ = project_crud.list(
        db,
        enabled=1,
        skip=0,
        limit=10000,
        id=admin_service.visible_project_ids(db, admin),
    )
    channels, _ = channel_crud.list(db, enabled=1, skip=0, limit=10000)
    return {
        "projects": [{"id": p.id, "name": p.name} for p in projects],
        "channels": [{"id": c.id, "name": c.name, "type": c.type} for c in channels],
        # Sort by ascending severity, consistent with the existing style of the project setOptions
        "levels": sorted(LEVEL_VALUES, key=LEVEL_VALUES.get),
        "default_interval_minutes": DEFAULT_INTERVAL_MINUTES,
    }


def _validate_channel(db: Session, channel_id: str) -> None:
    channel = channel_crud.get(db, channel_id)
    if channel is None or not channel.enabled:
        raise WebAPIError("error.channel.disabled")


def _validate_projects(db: Session, project_ids: list[str]) -> None:
    missing = [pid for pid in project_ids if project_crud.get(db, pid) is None]
    if missing:
        raise WebAPIError("error.config.project_missing", projects=", ".join(missing))


def _validate_levels(levels: list[str]) -> None:
    unknown = [lv for lv in levels if lv not in LEVEL_VALUES]
    if unknown:
        raise WebAPIError("error.config.level_invalid", levels=", ".join(unknown))


def _check_name(db: Session, name: str, exclude_id: str | None = None) -> None:
    if config_crud.exists_by_name(db, name, exclude_id):
        raise WebAPIError("error.config.name_exists", name=name)


def create(db: Session, admin: Admin, req: ConfigCreate) -> NotificationConfig:
    _validate_channel(db, req.channel_id)
    _validate_projects(db, req.project_ids)
    _validate_levels(req.levels)
    _check_name(db, req.name)
    _ensure_writable(db, admin, req.project_ids)
    return config_crud.create(db, req.model_dump())


def update(db: Session, admin: Admin, config_id: str, req: ConfigUpdate) -> NotificationConfig:
    row = visible_config(db, admin, config_id)
    data = req.model_dump(exclude_unset=True)

    # Before change: existing bound projects must be writable; after change: new bound projects must be too
    _ensure_writable(db, admin, list(row.project_ids or []))
    if data.get("channel_id") is not None:
        _validate_channel(db, data["channel_id"])
    if data.get("project_ids") is not None:
        _validate_projects(db, data["project_ids"])
        _ensure_writable(db, admin, data["project_ids"])
    if data.get("levels") is not None:
        _validate_levels(data["levels"])
    if data.get("name") and data["name"] != row.name:
        _check_name(db, data["name"], exclude_id=config_id)

    return config_crud.update(db, row, data)


def remove(db: Session, admin: Admin, config_id: str) -> NotificationConfig:
    """Soft delete: set enabled to 0; the row is retained and can be restored."""
    row = visible_config(db, admin, config_id)
    _ensure_writable(db, admin, list(row.project_ids or []))
    return config_crud.set_enabled(db, row, False)


def restore(db: Session, admin: Admin, config_id: str) -> NotificationConfig:
    row = visible_config(db, admin, config_id)
    _ensure_writable(db, admin, list(row.project_ids or []))
    return config_crud.set_enabled(db, row, True)


def to_out(db: Session, row: NotificationConfig) -> dict:
    """ORM -> output dict, inlining channel name/type and project names (for direct list display)."""
    channel = channel_crud.get(db, row.channel_id) if row.channel_id else None
    projects, _ = project_crud.list(db, enabled=1, skip=0, limit=10000)
    name_map = {p.id: p.name for p in projects}
    project_ids = list(row.project_ids or [])
    return {
        "id": row.id,
        "name": row.name,
        "project_ids": project_ids,
        "project_names": [name_map.get(pid, pid) for pid in project_ids],
        "channel_id": row.channel_id,
        "channel_name": channel.name if channel else None,
        "channel_type": channel.type if channel else None,
        "levels": list(row.levels or []),
        "interval_minutes": row.interval_minutes,
        "dedup_by_error": row.dedup_by_error,
        "enabled": row.enabled,
        "active": row.active,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
    }
