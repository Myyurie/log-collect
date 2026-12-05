# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Notification config CRUD.

The notification_config table is ReplacingMergeTree (order_by=[id]):
reads include FINAL dedupe (automatic in base class); version cannot be UPDATEd,
all changes go through _insert_new_version: keep the original id, version increments, insert a new row with all fields.
project_ids is Array(String); filtering by project uses ClickHouse's has().
"""

from datetime import datetime

from sqlalchemy.orm import Session

from models.notification_config import NotificationConfig
from utils.common import next_version

from web_api.crud.base import CRUDBase

# UInt8 columns must store 0/1, a bool cannot be inserted directly
_BOOL_FIELDS = ("enabled", "active", "dedup_by_error")


class NotificationConfigCRUD(CRUDBase[NotificationConfig]):
    keyword_fields = ("name",)

    def list(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 20,
        keyword: str | None = None,
        name: str | None = None,
        project_id: str | None = None,
        project_ids: set[str] | list[str] | None = None,
        enabled: bool | None = None,
    ) -> tuple[list[NotificationConfig], int]:
        """List + total. A config is selected if project_id matches any project it is bound to.

        project_ids is the permission-narrowed "visible project set", with the same semantics as project_id's
        "any match" (hasAny); when empty, return an empty result directly without hitting the DB.
        """
        if project_ids is not None:
            allowed = list(set(project_ids))
            if not allowed:
                return [], 0

        filters: dict = {}
        if enabled is not None:
            filters["enabled"] = 1 if enabled else 0
        if name is not None:
            filters["name"] = name
        where, params = self._where(filters)
        if project_id:
            clause = "has(project_ids, :pid)"
            where = f"{where} AND {clause}" if where else f" WHERE {clause}"
            params["pid"] = project_id
        if project_ids is not None:
            placeholders = []
            for offset, pid in enumerate(allowed):
                key = f"pvis{offset}"
                placeholders.append(f":{key}")
                params[key] = pid
            clause = f"hasAny(project_ids, [{', '.join(placeholders)}])"
            where = f"{where} AND {clause}" if where else f" WHERE {clause}"
        where, keyword_params = self._where_keyword(where, keyword)
        params.update(keyword_params)
        return self._paginate(db, where, params, skip=skip, limit=limit)

    def _insert_new_version(
        self, db: Session, obj: NotificationConfig, **changes
    ) -> NotificationConfig:
        """Insert a new version based on the existing row: id unchanged, version increments, unchanged fields carried over as-is."""
        for field in _BOOL_FIELDS:
            if field in changes and changes[field] is not None:
                changes[field] = 1 if changes[field] else 0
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
            "version": next_version(obj.version),
        }
        fields.update(changes)
        new_obj = NotificationConfig(updated_at=datetime.now(), **fields)
        if obj in db:  # An object already expunged by a prior write operation cannot be expunged again
            db.expunge(obj)
        db.add(new_obj)
        db.commit()
        return new_obj

    def create(self, db: Session, obj_in: dict) -> NotificationConfig:
        """Override base class: convert UInt8 column bools to 0/1, fill defaults for unspecified fields."""
        data = dict(obj_in)
        for field in _BOOL_FIELDS:
            if data.get(field) is not None:
                data[field] = 1 if data[field] else 0
        data.setdefault("enabled", 1)
        data.setdefault("active", 1)
        data.setdefault("dedup_by_error", 0)
        data.setdefault("interval_minutes", 30)
        return super().create(db, data)

    def update(
        self, db: Session, obj: NotificationConfig, obj_in: dict
    ) -> NotificationConfig:
        """Override base class: change to inserting a new version row (bool -> 0/1 handled in _insert_new_version)."""
        return self._insert_new_version(db, obj, **obj_in)

    def set_enabled(
        self, db: Session, obj: NotificationConfig, enabled: bool
    ) -> NotificationConfig:
        """Soft delete / restore: only flip enabled, the row is retained."""
        return self._insert_new_version(db, obj, enabled=1 if enabled else 0)

    def exists_by_name(self, db: Session, name: str, exclude_id: str | None = None) -> bool:
        """Whether the name is already taken by an enabled config (exclude self when editing)."""
        rows, _ = self.list(db, name=name, enabled=1, skip=0, limit=2)
        return any(row.id != exclude_id for row in rows)

    def list_enabled_by_channel(
        self, db: Session, channel_id: str
    ) -> list[NotificationConfig]:
        """Enabled configs bound to the specified channel. Used before deleting a channel to check whether it is still referenced."""
        where, params = self._where({"channel_id": channel_id, "enabled": 1})
        rows, _ = self._paginate(db, where, params, skip=0, limit=1000)
        return rows


config_crud = NotificationConfigCRUD(NotificationConfig)
