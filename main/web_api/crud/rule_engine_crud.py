# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Rule engine CRUD.

The rule_engine table is ReplacingMergeTree (order_by=[project_id, id]):
reads include FINAL dedupe (automatic in base class); version cannot be UPDATEd,
all changes go through _insert_new_version: keep the original id, version increments, insert a new row with all fields.
"""

from datetime import datetime

from sqlalchemy.orm import Session

from models.rule_engine import RuleEngine
from utils.common import next_version

from web_api.crud.base import CRUDBase

# UInt8 columns must store 0/1, a bool cannot be inserted directly
_BOOL_FIELDS = ("enabled", "smart_date_enabled")


class RuleEngineCRUD(CRUDBase[RuleEngine]):
    keyword_fields = ("name", "filename_pattern")

    def get_by_project(self, db: Session, project_id: str) -> RuleEngine | None:
        """Get the current rule for this project (1:1).

        No enabled filter: the row remains after soft delete, so reconfiguring revives the same row,
        avoiding accumulating multiple rules for the same project_id. Take the latest by version.
        """
        return (
            db.query(RuleEngine)
            .filter_by(project_id=project_id)
            .order_by(RuleEngine.version.desc())
            .limit(1)
            .first()
        )

    def list_by_project(
        self,
        db: Session,
        project_id: str,
        *,
        skip: int = 0,
        limit: int = 20,
        keyword: str | None = None,
        enabled: bool | None = True,
    ) -> tuple[list[RuleEngine], int]:
        """Rule list under a project, defaults to only listing undeleted ones."""
        filters = {"project_id": project_id}
        if enabled is not None:
            filters["enabled"] = 1 if enabled else 0
        return self.list(db, skip=skip, limit=limit, keyword=keyword, **filters)

    def _insert_new_version(self, db: Session, obj: RuleEngine, **changes) -> RuleEngine:
        """Insert a new version based on the existing row: id unchanged, version increments, unchanged fields carried over as-is."""
        for field in _BOOL_FIELDS:
            if field in changes and changes[field] is not None:
                changes[field] = 1 if changes[field] else 0
        fields = {
            "id": obj.id,
            "project_id": obj.project_id,
            "name": obj.name,
            "filename_pattern": obj.filename_pattern,
            "split_pattern": obj.split_pattern,
            "date_formats": obj.date_formats,
            "smart_date_enabled": obj.smart_date_enabled,
            "path_date_format": obj.path_date_format,
            "timezone": obj.timezone,
            "default_level": obj.default_level,
            "priority": obj.priority,
            "enabled": obj.enabled,
            "created_at": obj.created_at,
            "version": next_version(obj.version),
        }
        fields.update(changes)
        new_obj = RuleEngine(updated_at=datetime.now(), **fields)
        if obj in db:  # An object already expunged by a prior write operation cannot be expunged again
            db.expunge(obj)
        db.add(new_obj)
        db.commit()
        return new_obj

    def create(self, db: Session, obj_in: dict) -> RuleEngine:
        """Override base class: convert UInt8 column bools to 0/1, give defaults for enabled/priority."""
        data = {
            k: (1 if v else 0) if k in _BOOL_FIELDS and v is not None else v
            for k, v in obj_in.items()
        }
        data.setdefault("enabled", 1)
        data.setdefault("priority", 0)
        return super().create(db, data)

    def update(self, db: Session, obj: RuleEngine, obj_in: dict) -> RuleEngine:
        """Override base class: change to inserting a new version row (bool -> 0/1 handled in _insert_new_version)."""
        return self._insert_new_version(db, obj, **obj_in)

    def set_enabled(self, db: Session, obj: RuleEngine, enabled: bool) -> RuleEngine:
        """Soft delete / restore: only flip enabled, the row is retained."""
        return self._insert_new_version(db, obj, enabled=1 if enabled else 0)


rule_engine_crud = RuleEngineCRUD(RuleEngine)
