# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Global query routes for login logs / operation logs (read-only).

Difference from `/{admin_id}/login-logs` under admins.py: this is a cross-administrator global list,
with filter conditions of time range + operating user (exact username match). Read-only endpoints do not write operation logs.

Permissions: global super only. Audit data contains the usernames, IPs, access paths and operation descriptions of all accounts;
showing it to a viewer is equivalent to leaking "which accounts exist in the system and who changed what when",
consistent with the tightened policy in admins.py.
"""

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from web_api.api.deps import get_db, require_unrestricted
from web_api.crud.admin_log_crud import login_log_crud, operation_log_crud
from web_api.schemas.admin import AdminLoginLogOut, AdminOperationLogOut
from web_api.schemas.common import PageData, ResponseModel

router = APIRouter(prefix="/admin-logs", tags=["Admin Logs"])


@router.get("/login", summary="Login log list (super only)")
def list_login_logs(
    skip: int = 0,
    limit: int = Query(default=20, ge=1, le=200),
    username: str | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    db: Session = Depends(get_db),
    _: object = Depends(require_unrestricted),
) -> ResponseModel:
    """username is an exact match (not fuzzy); start_time / end_time filter by created_at."""
    rows, total = login_log_crud.list_logs(
        db,
        skip=skip,
        limit=limit,
        username=username.strip() if username else None,
        start_time=start_time,
        end_time=end_time,
    )
    items = [AdminLoginLogOut.model_validate(r) for r in rows]
    return ResponseModel(
        data=PageData[AdminLoginLogOut](items=items, total=total, skip=skip, limit=limit)
    )


@router.get("/operation", summary="Operation log list (super only)")
def list_operation_logs(
    skip: int = 0,
    limit: int = Query(default=20, ge=1, le=200),
    username: str | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    db: Session = Depends(get_db),
    _: object = Depends(require_unrestricted),
) -> ResponseModel:
    """username is an exact match (not fuzzy); start_time / end_time filter by created_at."""
    rows, total = operation_log_crud.list_logs(
        db,
        skip=skip,
        limit=limit,
        username=username.strip() if username else None,
        start_time=start_time,
        end_time=end_time,
    )
    items = [AdminOperationLogOut.model_validate(r) for r in rows]
    return ResponseModel(
        data=PageData[AdminOperationLogOut](
            items=items, total=total, skip=skip, limit=limit
        )
    )
