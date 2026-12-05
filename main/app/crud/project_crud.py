# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Project CRUD: query enabled projects, get a single project by ID.

The project table is a ReplacingMergeTree; when the background merge lags, multiple version rows remain for the same id.
Filtering by enabled before merging reads stale invalidated versions (e.g. a just soft-deleted project still
appears via its old enabled=1 row). Therefore you must **first take the latest version row for each id, then check enabled**;
reversing the order (where enabled=1 first) filters out the new row and keeps only the old one.
Use ORDER BY version DESC + LIMIT 1 (.final() silently no-ops with the current driver).
"""

from sqlalchemy.orm import Session

from models.project import Project


def _latest_rows(db: Session) -> list[Project]:
    """Latest version row for each id."""
    rows = db.query(Project).order_by(Project.id, Project.version.desc()).all()
    latest: dict[str, Project] = {}
    for row in rows:
        latest.setdefault(row.id, row)
    return list(latest.values())


def list_enabled(db: Session) -> list[Project]:
    """Enabled projects (judged by the latest version row)."""
    return [p for p in _latest_rows(db) if p.enabled]


def get(db: Session, project_id: str) -> Project | None:
    """Get the latest version row by ID; returns None if absent."""
    rows = (
        db.query(Project)
        .filter(Project.id == project_id)
        .order_by(Project.version.desc())
        .limit(1)
        .all()
    )
    return rows[0] if rows else None
