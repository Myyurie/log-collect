# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Project CRUD.

The project table is ReplacingMergeTree: reads always include FINAL dedupe
(the base class adds it automatically per table engine; do not use the ORM's .final(), see README key convention 3).
The version column cannot be UPDATEd; all changes go through _insert_new_version: keep the original id, version increments, insert a new row with all fields.
"""

from datetime import datetime

from sqlalchemy.orm import Session

from models.project import Project
from utils.common import next_version

from web_api.crud.base import CRUDBase

# UInt8 columns must store 0/1, a bool cannot be inserted directly
_BOOL_FIELDS = ("enabled", "init_load")


class ProjectCRUD(CRUDBase[Project]):
    keyword_fields = ("name", "description", "root_path")  # columns for keyword fuzzy matching

    def list(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 20,
        keyword: str | None = None,
        enabled: bool | None = None,
        **filters,
    ) -> tuple[list[Project], int]:
        """List + total. enabled semantics see project_service.list_projects.

        Additional filters are passed through to the base class (e.g. `id=[...]` to filter by visible project set).
        """
        if enabled is not None:
            filters["enabled"] = 1 if enabled else 0
        return super().list(db, skip=skip, limit=limit, keyword=keyword, **filters)

    def _insert_new_version(self, db: Session, obj: Project, **changes) -> Project:
        """Insert a new version based on the existing row: id unchanged, version+1, unchanged fields carried over as-is."""
        for field in _BOOL_FIELDS:
            if field in changes and changes[field] is not None:
                changes[field] = 1 if changes[field] else 0
        fields = {
            "id": obj.id,
            "name": obj.name,
            "root_path": obj.root_path,
            "source_type": obj.source_type or "file",
            "description": obj.description,
            "enabled": obj.enabled,
            "init_load": obj.init_load,
            "init_load_max": obj.init_load_max or 0,
            "created_at": obj.created_at,
            "version": next_version(obj.version),
        }
        fields.update(changes)
        new_obj = Project(updated_at=datetime.now(), **fields)
        if obj in db:  # An object already expunged by a prior write operation cannot be expunged again
            db.expunge(obj)
        db.add(new_obj)
        db.commit()
        return new_obj

    def create(self, db: Session, obj_in: dict) -> Project:
        """Override base class: convert UInt8 column bools to 0/1, enabled defaults to enabled if unspecified."""
        data = {k: (1 if v else 0) if k in _BOOL_FIELDS and v is not None else v
                for k, v in obj_in.items()}
        data.setdefault("enabled", 1)
        data.setdefault("source_type", "file")
        data.setdefault("init_load_max", 0)
        return super().create(db, data)

    def update(self, db: Session, obj: Project, obj_in: dict) -> Project:
        """Override base class: change to inserting a new version row (bool -> 0/1 handled in _insert_new_version)."""
        return self._insert_new_version(db, obj, **obj_in)

    def set_enabled(self, db: Session, obj: Project, enabled: bool) -> Project:
        """Soft delete / restore: only flip enabled, the row is retained."""
        return self._insert_new_version(db, obj, enabled=1 if enabled else 0)

    def all_enabled_ids(self, db: Session) -> list[str]:
        """Ids of all undeleted projects. Permission checks need to resolve the role per project, so take the full set first then filter."""
        rows, _ = self.list(db, enabled=1, skip=0, limit=100000)
        return [p.id for p in rows]

    def list_enabled_for_compose(self, db: Session) -> list[Project]:
        """For compose sync: enabled projects that have a root_path (only id/root_path/enabled needed).

        Those with an empty path are skipped by compose_sync; not filtered in advance here, keeping a single responsibility.
        """
        rows, _ = self.list(db, enabled=1, skip=0, limit=100000)
        return rows


project_crud = ProjectCRUD(Project)
