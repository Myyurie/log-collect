# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""System config route: read/write of the log retention period (global super only)."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from i18n.catalog import translate
from i18n.context import current_locale
from web_api.api.deps import get_db, log_operation, require_unrestricted
from web_api.schemas.common import ResponseModel
from web_api.schemas.system import SystemConfigOut, SystemConfigUpdate
from web_api.service import system_config_service

router = APIRouter(prefix="/system", tags=["System"])


@router.get("/config", summary="Read system config (super only)")
def get_config(
    db: Session = Depends(get_db),
    _: object = Depends(require_unrestricted),
) -> ResponseModel:
    return ResponseModel(data=SystemConfigOut.model_validate(system_config_service.get_config(db)))


@router.put("/config", summary="Update system config (super only)")
def update_config(
    req: SystemConfigUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current=Depends(require_unrestricted),
) -> ResponseModel:
    data = system_config_service.update_config(db, req.log_retention_days)
    days = data["log_retention_days"]
    detail_key = "audit.system.update_retention" if days > 0 else "audit.system.disable_cleanup"
    log_operation(db, request, current, detail=translate(detail_key, current_locale(), days=days))
    return ResponseModel(message=translate("ok.saved", current_locale()), data=SystemConfigOut.model_validate(data))
