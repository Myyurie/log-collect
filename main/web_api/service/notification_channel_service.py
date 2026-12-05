# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Notification channel business: CRUD for channel configs; delete is soft delete (flip enabled).

The write entry actually constructs a channel instance once (build_channel), intercepting errors such as "missing config item"
at save time, rather than leaving them to fail silently in the runtime alerting thread.
"""

import json

from sqlalchemy.orm import Session

from core.notify.base import (
    ChannelConfigError,
    NotificationMessage,
    build_channel,
    registered_types,
)
from consts.channel_const import channel_meta
from i18n.catalog import translate
from i18n.context import current_locale
from models.notification_channel import NotificationChannel

from web_api.crud.notification_channel_crud import channel_crud
from web_api.crud.notification_config_crud import config_crud
from web_api.schemas.notification import ChannelCreate, ChannelUpdate
from web_api.utils.errors import NotFoundError, WebAPIError


def get(db: Session, channel_id: str) -> NotificationChannel:
    row = channel_crud.get(db, channel_id)
    if row is None:
        raise NotFoundError("error.not_found.notification_channel")
    return row


def list_channels(
    db: Session,
    *,
    skip: int = 0,
    limit: int = 20,
    keyword: str | None = None,
    enabled: bool | None = True,
) -> tuple[list[NotificationChannel], int]:
    return channel_crud.list(db, skip=skip, limit=limit, keyword=keyword, enabled=enabled)


def list_options() -> list[dict]:
    """Available channel types: list only registered implementations, ensuring "selectable means sendable"."""
    return [channel_meta(t) for t in registered_types()]


def _validate_config(channel_type: str, config: dict) -> None:
    """Validate the config with the real channel implementation; raise a business exception when a required item is missing."""
    if channel_type not in registered_types():
        raise WebAPIError("error.channel.unimplemented", type=channel_type)
    try:
        build_channel(channel_type, config or {})
    except ChannelConfigError as exc:
        raise WebAPIError("error.channel.config_incomplete", detail=str(exc)) from exc


def test_config(channel_type: str, config: dict) -> None:
    """Instantiate the channel from the form config and actually send a test message, verifying it can truly be delivered.

    - Missing config item (at build time): raise a business exception; the frontend displays the missing items.
    - Send failure (network / address / auth): the channel internally folds the exception into SendResult(ok=False);
      it is converted here into a readable business exception, avoiding side effects beyond unauthorized probing of upstream ports.
    """
    if channel_type not in registered_types():
        raise WebAPIError("error.channel.unimplemented", type=channel_type)
    try:
        channel = build_channel(channel_type, config or {})
    except ChannelConfigError as exc:
        raise WebAPIError("error.channel.config_incomplete", detail=str(exc)) from exc

    message = NotificationMessage(
        title="Test notification",
        content="This is a test message: the channel config is reachable and can send alerts.",
        level="info",
    )
    result = channel.send(message)
    if not result.ok:
        raise WebAPIError(
            "error.channel.send_failed",
            error=result.error or translate("error.docker.unknown", current_locale()),
        )


def _check_name(db: Session, name: str, exclude_id: str | None = None) -> None:
    if channel_crud.exists_by_name(db, name, exclude_id):
        raise WebAPIError("error.channel.name_exists", name=name)


def create(db: Session, req: ChannelCreate) -> NotificationChannel:
    _validate_config(req.type, req.config)
    _check_name(db, req.name)
    return channel_crud.create(
        db,
        {
            "name": req.name,
            "type": req.type,
            "config": req.config,
            "enabled": req.enabled,
        },
    )


def update(db: Session, channel_id: str, req: ChannelUpdate) -> NotificationChannel:
    row = get(db, channel_id)
    data = req.model_dump(exclude_unset=True)

    # type is not in the input; validate the config with the existing row; skip when config is not sent (keep old config)
    if "config" in data and data["config"] is not None:
        _validate_config(row.type, data["config"])
    if "name" in data and data["name"] and data["name"] != row.name:
        _check_name(db, data["name"], exclude_id=channel_id)

    return channel_crud.update(db, row, data)


def remove(db: Session, channel_id: str) -> NotificationChannel:
    """Soft delete: set enabled to 0; the row is retained and can be restored.

    Refuse deletion when still referenced by notification configs: deleting would make those configs unable to find the channel at alert time.
    """
    row = get(db, channel_id)
    bound = config_crud.list_enabled_by_channel(db, channel_id)
    if bound:
        names = "".join(f"[{c.name}]" for c in bound)
        raise WebAPIError("error.config.channel_bound", names=names)
    return channel_crud.set_enabled(db, row, False)


def restore(db: Session, channel_id: str) -> NotificationChannel:
    row = get(db, channel_id)
    return channel_crud.set_enabled(db, row, True)


def to_out(row: NotificationChannel) -> dict:
    """ORM -> output dict; config is deserialized, bad data falls back to an empty dict."""
    try:
        config = json.loads(row.config) if row.config else {}
    except (json.JSONDecodeError, TypeError):
        config = {}
    if not isinstance(config, dict):
        config = {}
    return {
        "id": row.id,
        "name": row.name,
        "type": row.type,
        "config": config,
        "enabled": row.enabled,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
    }
