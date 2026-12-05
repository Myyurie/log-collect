# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Administrator management routes.

The entire module is available only to global super: the administrator list and logs are config/audit data;
leaking them to a viewer would expose "which accounts exist in the system, each with what role, who changed what when".
Write operations are audited on success.
"""

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from i18n.catalog import translate
from i18n.context import current_locale
from web_api.api.deps import get_db, log_operation, require_unrestricted
from web_api.crud.admin_log_crud import login_log_crud, operation_log_crud
from web_api.schemas.admin import (
    AdminCreate,
    AdminLoginLogOut,
    AdminOperationLogOut,
    AdminOut,
    AdminUpdate,
)
from web_api.schemas.common import PageData, ResponseModel
from web_api.service import admin_service

router = APIRouter(prefix="/admins", tags=["Administrators"])


@router.get("", summary="List administrators (super only)")
def list_admins(
    skip: int = 0,
    limit: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
    _: object = Depends(require_unrestricted),
) -> ResponseModel:
    admins, total = admin_service.list_admins(db, skip=skip, limit=limit)
    items = [AdminOut.model_validate(admin_service.admin_out(a)) for a in admins]
    return ResponseModel(data=PageData[AdminOut](items=items, total=total, skip=skip, limit=limit))


@router.get("/{admin_id}", summary="Administrator detail (super only)")
def get_admin(
    admin_id: str,
    db: Session = Depends(get_db),
    _: object = Depends(require_unrestricted),
) -> ResponseModel:
    admin = admin_service.get(db, admin_id)
    return ResponseModel(data=AdminOut.model_validate(admin_service.admin_out(admin)))


@router.post("", status_code=201, summary="Create administrator")
def create_admin(
    req: AdminCreate,
    request: Request,
    db: Session = Depends(get_db),
    current: object = Depends(require_unrestricted),
) -> ResponseModel:
    admin = admin_service.create(db, req)
    log_operation(db, request, current, target=admin.id, detail=translate("audit.admin.create", current_locale()))
    return ResponseModel(
        message="created",
        data=AdminOut.model_validate(admin_service.admin_out(admin)),
    )


@router.patch("/{admin_id}", summary="Update administrator (incl. project roles)")
def update_admin(
    admin_id: str,
    req: AdminUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current: object = Depends(require_unrestricted),
) -> ResponseModel:
    admin = admin_service.update(db, admin_id, req)
    log_operation(db, request, current, target=admin_id, detail=translate("audit.admin.update", current_locale()))
    return ResponseModel(data=AdminOut.model_validate(admin_service.admin_out(admin)))


@router.delete("/{admin_id}", status_code=204, summary="Delete administrator")
def delete_admin(
    admin_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current: object = Depends(require_unrestricted),
) -> None:
    admin_service.delete(db, admin_id)
    log_operation(db, request, current, target=admin_id, detail=translate("audit.admin.delete", current_locale()))


@router.get("/{admin_id}/login-logs", summary="Administrator login logs")
def list_login_logs(
    admin_id: str,
    skip: int = 0,
    limit: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
    _: object = Depends(require_unrestricted),
) -> ResponseModel:
    admin = admin_service.get(db, admin_id)
    logs = login_log_crud.list_by_username(db, admin.username, skip=skip, limit=limit)
    return ResponseModel(
        data=PageData[AdminLoginLogOut](
            items=[AdminLoginLogOut.model_validate(x) for x in logs],
            total=len(logs),
            skip=skip,
            limit=limit,
        )
    )


@router.get("/{admin_id}/operation-logs", summary="Administrator operation logs")
def list_operation_logs(
    admin_id: str,
    skip: int = 0,
    limit: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
    _: object = Depends(require_unrestricted),
) -> ResponseModel:
    admin_service.get(db, admin_id)  # verify existence
    logs = operation_log_crud.list_by_admin(db, admin_id, skip=skip, limit=limit)
    return ResponseModel(
        data=PageData[AdminOperationLogOut](
            items=[AdminOperationLogOut.model_validate(x) for x in logs],
            total=len(logs),
            skip=skip,
            limit=limit,
        )
    )
