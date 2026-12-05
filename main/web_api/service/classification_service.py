# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Log classification business: per-project level decision rules, CRUD. Delete is soft delete (flip enabled)."""

from sqlalchemy.orm import Session

from models.log_classification import LogClassification

from web_api.crud.log_classification_crud import log_classification_crud
from web_api.schemas.classification import (
    LEVEL_VALUES,
    ClassificationCreate,
    ClassificationUpdate,
)
from web_api.utils.errors import NotFoundError, WebAPIError


def get(db: Session, classification_id: str) -> LogClassification:
    row = log_classification_crud.get(db, classification_id)
    if row is None:
        raise NotFoundError("error.not_found.classification")
    return row


def list_classifications(
    db: Session,
    project_id: str,
    *,
    skip: int = 0,
    limit: int = 20,
    keyword: str | None = None,
    enabled: bool | None = True,
) -> tuple[list[LogClassification], int]:
    return log_classification_crud.list_by_project(
        db, project_id, skip=skip, limit=limit, keyword=keyword, enabled=enabled
    )


def create(db: Session, req: ClassificationCreate) -> LogClassification:
    data = req.model_dump()
    # level_value is derived by the backend from level; the frontend is not allowed to supply it directly
    data["level_value"] = LEVEL_VALUES[req.level]
    return log_classification_crud.create(db, data)


def update(db: Session, classification_id: str, req: ClassificationUpdate) -> LogClassification:
    row = get(db, classification_id)
    data = req.model_dump(exclude_unset=True)
    if data.get("level") is not None:
        data["level_value"] = LEVEL_VALUES[data["level"]]

    # The "fill at least one" check looks at the merged full row: this submission only clears keywords,
    # but the DB's match_pattern has a value, so it is still valid
    merged_regex = (data.get("match_pattern", row.match_pattern) or "").strip()
    merged_keywords = (data.get("keywords", row.keywords) or "").strip()
    if not merged_regex and not merged_keywords:
        raise WebAPIError("error.classification.matcher_required")

    return log_classification_crud.update(db, row, data)


def remove(db: Session, classification_id: str) -> LogClassification:
    """Soft delete: set enabled to 0; the row is retained and can be restored."""
    row = get(db, classification_id)
    return log_classification_crud.set_enabled(db, row, False)


def remove_by_project(db: Session, project_id: str) -> None:
    """When a project is deleted, cascade soft delete all its classifications (flip enabled row by row, rows retained)."""
    for row in log_classification_crud.list_enabled_by_project(db, project_id):
        log_classification_crud.set_enabled(db, row, False)
