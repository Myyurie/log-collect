# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Log classification CRUD: query enabled classification rules."""

from sqlalchemy.orm import Session

from models.log_classification import LogClassification


def list_enabled(db: Session, project_id: str) -> list[LogClassification]:
    return (
        db.query(LogClassification)
        .filter(
            LogClassification.project_id == project_id,
            LogClassification.enabled == 1,
        )
        .all()
    )
