# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Container collection registration CRUD (web_api side: synced on project create/update/delete).

project_container is ReplacingMergeTree (order_by=[project_id, id]):
reads include FINAL dedupe (automatic in base class); version cannot be UPDATEd,
all changes go through _insert_new_version: keep the original id, version increments, insert a new row with all fields.
"""

from datetime import datetime

from sqlalchemy.orm import Session

from models.project_container import ProjectContainer
from utils.common import next_version

from web_api.crud.base import CRUDBase

_BOOL_FIELDS = ("enabled",)


class ProjectContainerCRUD(CRUDBase[ProjectContainer]):
    def get_by_project(self, db: Session, project_id: str) -> ProjectContainer | None:
        """Get the current container registration for this project (1:1).

        No enabled filter: the row remains after soft delete, so reconfiguring revives the same row,
        avoiding accumulating multiple records for the same project_id. Take the latest by version.
        """
        return (
            db.query(ProjectContainer)
            .filter_by(project_id=project_id)
            .order_by(ProjectContainer.version.desc())
            .limit(1)
            .first()
        )

    def list_all_latest(self, db: Session) -> list[ProjectContainer]:
        """Latest-version registration for all projects (regardless of enabled).

        Used to determine "which containers already belong to a project": once registered it is treated as a container managed by the system,
        narrowing the container list / logs to the project scope. Take the row with the largest version per project_id.
        """
        rows = (
            db.query(ProjectContainer)
            .order_by(ProjectContainer.project_id, ProjectContainer.version.desc())
            .all()
        )
        latest: dict[str, ProjectContainer] = {}
        for row in rows:
            latest.setdefault(row.project_id, row)
        return list(latest.values())

    def _insert_new_version(
        self, db: Session, obj: ProjectContainer, **changes
    ) -> ProjectContainer:
        for field in _BOOL_FIELDS:
            if field in changes and changes[field] is not None:
                changes[field] = 1 if changes[field] else 0
        fields = {
            "id": obj.id,
            "project_id": obj.project_id,
            "container_name": obj.container_name,
            "stdout_level": obj.stdout_level,
            "stderr_level": obj.stderr_level,
            "last_ns": obj.last_ns or 0,
            "init_tail": obj.init_tail or 0,
            "enabled": obj.enabled,
            "created_at": obj.created_at,
            "version": next_version(obj.version),
        }
        fields.update(changes)
        new_obj = ProjectContainer(updated_at=datetime.now(), **fields)
        if obj in db:
            db.expunge(obj)
        db.add(new_obj)
        db.commit()
        return new_obj

    def create(self, db: Session, obj_in: dict) -> ProjectContainer:
        data = {
            k: (1 if v else 0) if k in _BOOL_FIELDS and v is not None else v
            for k, v in obj_in.items()
        }
        data.setdefault("enabled", 1)
        data.setdefault("last_ns", 0)
        data.setdefault("init_tail", 0)
        return super().create(db, data)

    def update(
        self, db: Session, obj: ProjectContainer, obj_in: dict
    ) -> ProjectContainer:
        return self._insert_new_version(db, obj, **obj_in)

    def set_enabled(
        self, db: Session, obj: ProjectContainer, enabled: bool
    ) -> ProjectContainer:
        return self._insert_new_version(db, obj, enabled=1 if enabled else 0)


project_container_crud = ProjectContainerCRUD(ProjectContainer)
