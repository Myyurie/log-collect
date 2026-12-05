# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Notification routes: notification channels + notification configs.

- Channels: the entire module is global super only. The channel read endpoint returns the raw `config`, which contains
  the webhook URL (with embedded access token) and SMTP credentials; these are platform-level sensitive configs
  that must not be readable by a viewer; write operations are likewise platform-level infrastructure, not tied to a project.
- Config read: filtered by visible projects; write: all bound projects must be writable (see notification_config_service)
- Delete is always soft delete (enabled=0); the row is retained; restore goes through an independent /restore route,
  avoiding confusion with the "PATCH enabled=false means delete" semantics
- Write operations are uniformly audited with an operation log on success
"""

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from i18n.catalog import translate
from i18n.context import current_locale
from web_api.api.deps import (
    get_current_admin,
    get_db,
    log_operation,
    require_unrestricted,
)
from web_api.schemas.common import PageData, ResponseModel
from web_api.schemas.notification import (
    ChannelCreate,
    ChannelOption,
    ChannelOut,
    ChannelTestRequest,
    ChannelUpdate,
    ConfigCreate,
    ConfigOut,
    ConfigSetOptions,
    ConfigUpdate,
)
from web_api.service import notification_channel_service as channel_service
from web_api.service import notification_config_service as config_service

channels_router = APIRouter(prefix="/notification_channels", tags=["Notification Channels"])
configs_router = APIRouter(prefix="/notification_configs", tags=["Notification Configs"])


# ==================== Notification channels ====================
# Note: named routes must be declared before /{channel_id}, otherwise they would be matched as an id


@channels_router.get("/getOptions", summary="Available channel types")
def get_channel_options(_: object = Depends(require_unrestricted)) -> ResponseModel:
    """List only implemented (engine-registered) channel types, for selection when creating a channel."""
    items = [ChannelOption(**o) for o in channel_service.list_options()]
    return ResponseModel(data={"channels": items})


@channels_router.post("/test", summary="Test channel config (send a real test message)")
def test_channel(
    req: ChannelTestRequest,
    _: object = Depends(require_unrestricted),
) -> ResponseModel:
    """No persistence: actually send a test message using the type + config from the form, which may not be saved yet.

    Send failures are converted by the service into a business exception (a readable failure reason); the frontend uses this to prompt the user to fix the config.
    """
    channel_service.test_config(req.type, req.config)
    return ResponseModel(message=translate("ok.test_ok", current_locale()))


@channels_router.get("", summary="Channel list")
def list_channels(
    skip: int = 0,
    limit: int = Query(default=20, ge=1, le=200),
    keyword: str | None = None,
    enabled: bool | None = True,
    db: Session = Depends(get_db),
    _: object = Depends(require_unrestricted),
) -> ResponseModel:
    rows, total = channel_service.list_channels(
        db, skip=skip, limit=limit, keyword=keyword, enabled=enabled
    )
    items = [ChannelOut.model_validate(channel_service.to_out(r)) for r in rows]
    return ResponseModel(
        data=PageData[ChannelOut](items=items, total=total, skip=skip, limit=limit)
    )


@channels_router.post("", status_code=201, summary="Create channel")
def create_channel(
    req: ChannelCreate,
    request: Request,
    db: Session = Depends(get_db),
    current: object = Depends(require_unrestricted),
) -> ResponseModel:
    row = channel_service.create(db, req)
    log_operation(db, request, current, target=row.id, detail=translate("audit.channel.create", current_locale(), name=req.name))
    return ResponseModel(message="created", data=ChannelOut.model_validate(channel_service.to_out(row)))


@channels_router.get("/{channel_id}", summary="Channel detail")
def get_channel(
    channel_id: str,
    db: Session = Depends(get_db),
    _: object = Depends(require_unrestricted),
) -> ResponseModel:
    row = channel_service.get(db, channel_id)
    return ResponseModel(data=ChannelOut.model_validate(channel_service.to_out(row)))


@channels_router.patch("/{channel_id}", summary="Update channel (type is immutable)")
def update_channel(
    channel_id: str,
    req: ChannelUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current: object = Depends(require_unrestricted),
) -> ResponseModel:
    row = channel_service.update(db, channel_id, req)
    log_operation(db, request, current, target=channel_id, detail=translate("audit.channel.update", current_locale(), name=row.name))
    return ResponseModel(data=ChannelOut.model_validate(channel_service.to_out(row)))


@channels_router.delete("/{channel_id}", summary="Delete channel (soft delete)")
def delete_channel(
    channel_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current: object = Depends(require_unrestricted),
) -> ResponseModel:
    channel_service.remove(db, channel_id)
    log_operation(db, request, current, target=channel_id, detail=translate("audit.channel.delete", current_locale()))
    return ResponseModel(message=translate("ok.deleted", current_locale()))


@channels_router.patch("/{channel_id}/restore", summary="Restore channel")
def restore_channel(
    channel_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current: object = Depends(require_unrestricted),
) -> ResponseModel:
    row = channel_service.restore(db, channel_id)
    log_operation(db, request, current, target=channel_id, detail=translate("audit.channel.restore", current_locale(), name=row.name))
    return ResponseModel(data=ChannelOut.model_validate(channel_service.to_out(row)))


# ==================== Notification configs ====================
# Write permission is judged by "bound projects": all bound projects must be writable to allow modification (see notification_config_service)


@configs_router.get("/setOptions", summary="Config page options (projects / channels / levels; projects filtered by permission)")
def get_config_set_options(
    db: Session = Depends(get_db),
    current: object = Depends(get_current_admin),
) -> ResponseModel:
    return ResponseModel(data=ConfigSetOptions(**config_service.set_options(db, current)))


@configs_router.get("", summary="Config list (filtered by permission)")
def list_configs(
    skip: int = 0,
    limit: int = Query(default=20, ge=1, le=200),
    keyword: str | None = None,
    project_id: str | None = None,
    enabled: bool | None = True,
    db: Session = Depends(get_db),
    current: object = Depends(get_current_admin),
) -> ResponseModel:
    rows, total = config_service.list_configs(
        db,
        current,
        skip=skip,
        limit=limit,
        keyword=keyword,
        project_id=project_id,
        enabled=enabled,
    )
    items = [ConfigOut.model_validate(config_service.to_out(db, r)) for r in rows]
    return ResponseModel(
        data=PageData[ConfigOut](items=items, total=total, skip=skip, limit=limit)
    )


@configs_router.post("", status_code=201, summary="Create config (needs bound-project write permission)")
def create_config(
    req: ConfigCreate,
    request: Request,
    db: Session = Depends(get_db),
    current: object = Depends(get_current_admin),
) -> ResponseModel:
    row = config_service.create(db, current, req)
    log_operation(db, request, current, target=row.id, detail=translate("audit.config.create", current_locale(), name=req.name))
    return ResponseModel(
        message="created", data=ConfigOut.model_validate(config_service.to_out(db, row))
    )


@configs_router.get("/{config_id}", summary="Config detail (bound projects must be visible)")
def get_config(
    config_id: str,
    db: Session = Depends(get_db),
    current: object = Depends(get_current_admin),
) -> ResponseModel:
    row = config_service.visible_config(db, current, config_id)
    return ResponseModel(data=ConfigOut.model_validate(config_service.to_out(db, row)))


@configs_router.patch("/{config_id}", summary="Update config (needs bound-project write permission)")
def update_config(
    config_id: str,
    req: ConfigUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current: object = Depends(get_current_admin),
) -> ResponseModel:
    row = config_service.update(db, current, config_id, req)
    log_operation(db, request, current, target=config_id, detail=translate("audit.config.update", current_locale(), name=row.name))
    return ResponseModel(data=ConfigOut.model_validate(config_service.to_out(db, row)))


@configs_router.delete("/{config_id}", summary="Delete config (soft delete, needs bound-project write permission)")
def delete_config(
    config_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current: object = Depends(get_current_admin),
) -> ResponseModel:
    config_service.remove(db, current, config_id)
    log_operation(db, request, current, target=config_id, detail=translate("audit.config.delete", current_locale()))
    return ResponseModel(message=translate("ok.deleted", current_locale()))


@configs_router.patch("/{config_id}/restore", summary="Restore config (needs bound-project write permission)")
def restore_config(
    config_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current: object = Depends(get_current_admin),
) -> ResponseModel:
    row = config_service.restore(db, current, config_id)
    log_operation(db, request, current, target=config_id, detail=translate("audit.config.restore", current_locale(), name=row.name))
    return ResponseModel(data=ConfigOut.model_validate(config_service.to_out(db, row)))
