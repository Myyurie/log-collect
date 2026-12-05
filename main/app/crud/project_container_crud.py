# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Container collection registration CRUD (collection side: read-only lookup + cursor advancement)."""

from datetime import datetime

from sqlalchemy.orm import Session

from models.project_container import ProjectContainer


def get_by_project(db: Session, project_id: str) -> ProjectContainer | None:
    """Get the current container registration for the project (1:1), taking the latest row by version."""
    return (
        db.query(ProjectContainer)
        .filter_by(project_id=project_id)
        .order_by(ProjectContainer.version.desc())
        .limit(1)
        .first()
    )


def list_enabled(db: Session) -> list[ProjectContainer]:
    """All enabled registrations, taking the latest version row for each project_id.

    When the background merge lags, the same id has multiple version rows; you must take the latest by version
    before checking enabled, otherwise a just-disabled registration still appears via its old enabled=1 row.
    """
    rows = (
        db.query(ProjectContainer)
        .order_by(ProjectContainer.project_id, ProjectContainer.version.desc())
        .all()
    )
    latest: dict[str, ProjectContainer] = {}
    for row in rows:
        latest.setdefault(row.project_id, row)
    return [row for row in latest.values() if row.enabled]


def update_cursor(db: Session, obj: ProjectContainer, *, last_ns: int, init_tail: int | None = None) -> ProjectContainer:
    """Advance the nanosecond cursor: insert a new version row.

    The write order is guaranteed by the caller: ingest logs first, then call this function. Reversing the order loses data.
    """
    fields = {
        "id": obj.id,
        "project_id": obj.project_id,
        "container_name": obj.container_name,
        "stdout_level": obj.stdout_level,
        "stderr_level": obj.stderr_level,
        "last_ns": last_ns,
        "init_tail": obj.init_tail if init_tail is None else init_tail,
        "enabled": obj.enabled,
        "created_at": obj.created_at,
        "version": (obj.version or 0) + 1,
    }
    new_obj = ProjectContainer(updated_at=datetime.now(), **fields)
    if obj in db:
        db.expunge(obj)
    db.add(new_obj)
    db.commit()
    return new_obj
