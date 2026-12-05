# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Log classification CRUD.

The log_classification table is ReplacingMergeTree (order_by=[id]):
reads include FINAL dedupe (automatic in base class); version cannot be UPDATEd,
all changes go through _insert_new_version: keep the original id, version increments, insert a new row with all fields.
"""

from datetime import datetime

from sqlalchemy.orm import Session

from models.log_classification import LogClassification
from utils.common import next_version

from web_api.crud.base import CRUDBase

# UInt8 columns must store 0/1, a bool cannot be inserted directly
_BOOL_FIELDS = ("enabled",)


class LogClassificationCRUD(CRUDBase[LogClassification]):
    keyword_fields = ("name", "match_pattern", "keywords")

    def list_enabled_by_project(self, db: Session, project_id: str) -> list[LogClassification]:
        """All undeleted classifications under this project, unpaginated. Used for one-shot soft delete when deleting a project."""
        rows, _ = self.list(
            db, project_id=project_id, enabled=1, skip=0, limit=10000
        )
        return rows

    def list_by_project(
        self,
        db: Session,
        project_id: str,
        *,
        skip: int = 0,
        limit: int = 20,
        keyword: str | None = None,
        enabled: bool | None = True,
    ) -> tuple[list[LogClassification], int]:
        """Classification list under a project, defaults to only listing undeleted ones.

        Ordered by priority descending + created_at descending: when multiple classifications match the same log, the one with higher priority wins;
        the list order matches the decision order, making it easy to troubleshoot "why was this log judged as error".
        """
        filters = {"project_id": project_id}
        if enabled is not None:
            filters["enabled"] = 1 if enabled else 0
        return self.list(
            db,
            skip=skip,
            limit=limit,
            keyword=keyword,
            order_by="priority DESC, created_at DESC",
            **filters,
        )

    def _insert_new_version(
        self, db: Session, obj: LogClassification, **changes
    ) -> LogClassification:
        """Insert a new version based on the existing row: id unchanged, version increments, unchanged fields carried over as-is."""
        for field in _BOOL_FIELDS:
            if field in changes and changes[field] is not None:
                changes[field] = 1 if changes[field] else 0
        fields = {
            "id": obj.id,
            "project_id": obj.project_id,
            "rule_id": obj.rule_id,
            "name": obj.name,
            "category": obj.category,
            "match_pattern": obj.match_pattern,
            "keywords": obj.keywords,
            "keyword_mode": obj.keyword_mode or "any",
            "level": obj.level,
            "level_value": obj.level_value,
            "priority": obj.priority,
            "enabled": obj.enabled,
            "created_at": obj.created_at,
            "version": next_version(obj.version),
        }
        fields.update(changes)
        new_obj = LogClassification(updated_at=datetime.now(), **fields)
        if obj in db:  # An object already expunged by a prior write operation cannot be expunged again
            db.expunge(obj)
        db.add(new_obj)
        db.commit()
        return new_obj

    def create(self, db: Session, obj_in: dict) -> LogClassification:
        """Override base class: convert UInt8 column bools to 0/1, give defaults for priority etc."""
        data = {
            k: (1 if v else 0) if k in _BOOL_FIELDS and v is not None else v
            for k, v in obj_in.items()
        }
        data.setdefault("enabled", 1)
        data.setdefault("priority", 0)
        data.setdefault("keyword_mode", "any")
        return super().create(db, data)

    def update(self, db: Session, obj: LogClassification, obj_in: dict) -> LogClassification:
        """Override base class: change to inserting a new version row (bool -> 0/1 handled in _insert_new_version)."""
        return self._insert_new_version(db, obj, **obj_in)

    def set_enabled(self, db: Session, obj: LogClassification, enabled: bool) -> LogClassification:
        """Soft delete / restore: only flip enabled, the row is retained."""
        return self._insert_new_version(db, obj, enabled=1 if enabled else 0)


log_classification_crud = LogClassificationCRUD(LogClassification)
