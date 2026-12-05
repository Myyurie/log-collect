# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Log classification routes.

Permission rules (see consts/permission_const.py):
- List/detail: login is enough, but only classifications under projects **visible** to the current administrator are returned
- Create/edit/delete: require read-write permission on the project (a global super naturally satisfies it)
- Delete is soft delete (enabled=0); the row is retained

Note the source of project_id differs between create and edit: create has it in the body; edit/delete only have
classification_id, so the classification's project_id must be looked up first to judge permission.
"""

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from i18n.catalog import translate
from i18n.context import current_locale
from web_api.api.deps import (
    ensure_project_writable,
    get_current_admin,
    get_db,
    log_operation,
)
from web_api.schemas.classification import (
    ClassificationCreate,
    ClassificationOut,
    ClassificationUpdate,
)
from web_api.schemas.common import PageData, ResponseModel
from web_api.service import admin_service, classification_service

router = APIRouter(prefix="/classifications", tags=["Log Classifications"])


@router.get("", summary="Classification list (by project, must be visible)")
def list_classifications(
    project_id: str,
    skip: int = 0,
    limit: int = Query(default=20, ge=1, le=200),
    keyword: str | None = None,
    enabled: bool | None = True,
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    admin_service.ensure_project_readable(current, project_id)
    rows, total = classification_service.list_classifications(
        db, project_id, skip=skip, limit=limit, keyword=keyword, enabled=enabled
    )
    items = [ClassificationOut.model_validate(r) for r in rows]
    return ResponseModel(
        data=PageData[ClassificationOut](items=items, total=total, skip=skip, limit=limit)
    )


@router.get("/{classification_id}", summary="Classification detail (must be visible)")
def get_classification(
    classification_id: str,
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    row = classification_service.get(db, classification_id)
    admin_service.ensure_project_readable(current, row.project_id)
    return ResponseModel(data=ClassificationOut.model_validate(row))


@router.post("", status_code=201, summary="Create classification (needs project write permission)")
def create_classification(
    req: ClassificationCreate,
    request: Request,
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    ensure_project_writable(current, req.project_id)
    row = classification_service.create(db, req)
    log_operation(db, request, current, target=row.id, detail=translate("audit.classification.create", current_locale(), name=req.name))
    return ResponseModel(message="created", data=ClassificationOut.model_validate(row))


@router.patch("/{classification_id}", summary="Update classification (needs project write permission)")
def update_classification(
    classification_id: str,
    req: ClassificationUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    existing = classification_service.get(db, classification_id)
    ensure_project_writable(current, existing.project_id)
    row = classification_service.update(db, classification_id, req)
    log_operation(db, request, current, target=classification_id, detail=translate("audit.classification.update", current_locale(), name=row.name))
    return ResponseModel(data=ClassificationOut.model_validate(row))


@router.delete("/{classification_id}", summary="Delete classification (soft delete, needs project write permission)")
def delete_classification(
    classification_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    existing = classification_service.get(db, classification_id)
    ensure_project_writable(current, existing.project_id)
    row = classification_service.remove(db, classification_id)
    log_operation(db, request, current, target=classification_id, detail=translate("audit.classification.delete", current_locale(), name=row.name))
    return ResponseModel(message=translate("ok.deleted", current_locale()))
