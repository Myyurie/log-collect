# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Notification channel CRUD.

The notification_channel table is ReplacingMergeTree (order_by=[id]):
reads include FINAL dedupe (automatic in base class); version cannot be UPDATEd,
all changes go through _insert_new_version: keep the original id, version increments, insert a new row with all fields.
"""

import json
from datetime import datetime

from sqlalchemy.orm import Session

from models.notification_channel import NotificationChannel
from utils.common import next_version

from web_api.crud.base import CRUDBase

# UInt8 columns must store 0/1, a bool cannot be inserted directly
_BOOL_FIELDS = ("enabled",)


class NotificationChannelCRUD(CRUDBase[NotificationChannel]):
    keyword_fields = ("name", "type")

    def _insert_new_version(
        self, db: Session, obj: NotificationChannel, **changes
    ) -> NotificationChannel:
        """Insert a new version based on the existing row: id unchanged, version increments, unchanged fields carried over as-is."""
        for field in _BOOL_FIELDS:
            if field in changes and changes[field] is not None:
                changes[field] = 1 if changes[field] else 0
        fields = {
            "id": obj.id,
            "name": obj.name,
            "type": obj.type,
            "config": obj.config,
            "enabled": obj.enabled,
            "created_at": obj.created_at,
            "version": next_version(obj.version),
        }
        fields.update(changes)
        new_obj = NotificationChannel(updated_at=datetime.now(), **fields)
        if obj in db:  # An object already expunged by a prior write operation cannot be expunged again
            db.expunge(obj)
        db.add(new_obj)
        db.commit()
        return new_obj

    def create(self, db: Session, obj_in: dict) -> NotificationChannel:
        """Override base class: convert UInt8 column bools to 0/1, convert config dict to JSON string."""
        data = dict(obj_in)
        if isinstance(data.get("config"), dict):
            data["config"] = json.dumps(data["config"], ensure_ascii=False)
        for field in _BOOL_FIELDS:
            if data.get(field) is not None:
                data[field] = 1 if data[field] else 0
        data.setdefault("enabled", 1)
        return super().create(db, data)

    def update(
        self, db: Session, obj: NotificationChannel, obj_in: dict
    ) -> NotificationChannel:
        """Override base class: change to inserting a new version row (bool / config normalized before _insert_new_version)."""
        data = dict(obj_in)
        if isinstance(data.get("config"), dict):
            data["config"] = json.dumps(data["config"], ensure_ascii=False)
        return self._insert_new_version(db, obj, **data)

    def set_enabled(
        self, db: Session, obj: NotificationChannel, enabled: bool
    ) -> NotificationChannel:
        """Soft delete / restore: only flip enabled, the row is retained."""
        return self._insert_new_version(db, obj, enabled=1 if enabled else 0)

    def exists_by_name(self, db: Session, name: str, exclude_id: str | None = None) -> bool:
        """Whether the name is already taken by an enabled channel (exclude self when editing).

        Fetching 2 rows is enough to judge: if 2 match there is surely another; if 1 matches, check whether it is self.
        """
        rows, _ = self.list(db, name=name, enabled=1, skip=0, limit=2)
        return any(row.id != exclude_id for row in rows)

    def list_options(self, db: Session) -> list[NotificationChannel]:
        """All enabled channels, used for the channel dropdown in notification configs."""
        rows, _ = self.list(db, enabled=1, skip=0, limit=10000)
        return rows


channel_crud = NotificationChannelCRUD(NotificationChannel)
