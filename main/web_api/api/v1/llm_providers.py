# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""LLM provider routes.

- List/detail/format options: login is enough
- Create/edit/delete/restore/fetch models/toggle active: require global super
- Delete is soft delete (enabled=0); the row is retained
- "Active" is marked by selected, globally unique, guaranteed by service/crud
"""

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from i18n.catalog import translate
from i18n.context import current_locale
from web_api.api.deps import get_current_admin, get_db, log_operation, require_roles
from web_api.schemas.common import PageData, ResponseModel
from web_api.schemas.llm_provider import (
    FetchModelsRequest,
    ProviderCreate,
    ProviderFormatOption,
    ProviderOut,
    ProviderUpdate,
    format_options,
)
from web_api.service import llm_provider_service as service

router = APIRouter(prefix="/llm_providers", tags=["LLM Providers"])


@router.get("/getOptions", summary="Available API formats")
def get_format_options(_: object = Depends(get_current_admin)) -> ResponseModel:
    """List implemented API formats, for selection when creating a provider."""
    items: list[ProviderFormatOption] = format_options()
    return ResponseModel(data={"formats": items})


@router.post("/fetch_models", summary="Fetch model list from connection info")
def fetch_models(
    req: FetchModelsRequest,
    db: Session = Depends(get_db),
    _: object = Depends(require_roles("super")),
) -> ResponseModel:
    """Fetch the model list during add/edit using the config in the form (which may not be saved yet)."""
    models = service.fetch_models(db, req)
    return ResponseModel(data={"models": models})


@router.get("", summary="Provider list")
def list_providers(
    skip: int = 0,
    limit: int = Query(default=20, ge=1, le=200),
    keyword: str | None = None,
    enabled: bool | None = True,
    db: Session = Depends(get_db),
    _: object = Depends(get_current_admin),
) -> ResponseModel:
    rows, total = service.list_providers(
        db, skip=skip, limit=limit, keyword=keyword, enabled=enabled
    )
    items = [ProviderOut.model_validate(service.to_out(r)) for r in rows]
    return ResponseModel(
        data=PageData[ProviderOut](items=items, total=total, skip=skip, limit=limit)
    )


@router.post("", status_code=201, summary="Create provider")
def create_provider(
    req: ProviderCreate,
    request: Request,
    db: Session = Depends(get_db),
    current: object = Depends(require_roles("super")),
) -> ResponseModel:
    row = service.create(db, req)
    log_operation(db, request, current, target=row.id, detail=translate("audit.provider.create", current_locale(), name=req.name))
    return ResponseModel(
        message="created", data=ProviderOut.model_validate(service.to_out(row))
    )


@router.get("/{provider_id}", summary="Provider detail")
def get_provider(
    provider_id: str,
    db: Session = Depends(get_db),
    _: object = Depends(get_current_admin),
) -> ResponseModel:
    row = service.get(db, provider_id)
    return ResponseModel(data=ProviderOut.model_validate(service.to_out(row)))


@router.patch("/{provider_id}", summary="Update provider")
def update_provider(
    provider_id: str,
    req: ProviderUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current: object = Depends(require_roles("super")),
) -> ResponseModel:
    row = service.update(db, provider_id, req)
    log_operation(db, request, current, target=provider_id, detail=translate("audit.provider.update", current_locale(), name=row.name))
    return ResponseModel(data=ProviderOut.model_validate(service.to_out(row)))


@router.delete("/{provider_id}", summary="Delete provider (soft delete)")
def delete_provider(
    provider_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current: object = Depends(require_roles("super")),
) -> ResponseModel:
    row = service.get(db, provider_id)
    service.remove(db, provider_id)
    log_operation(db, request, current, target=provider_id, detail=translate("audit.provider.delete", current_locale(), name=row.name))
    return ResponseModel(message=translate("ok.deleted", current_locale()))


@router.patch("/{provider_id}/restore", summary="Restore provider")
def restore_provider(
    provider_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current: object = Depends(require_roles("super")),
) -> ResponseModel:
    row = service.restore(db, provider_id)
    log_operation(db, request, current, target=provider_id, detail=translate("audit.provider.restore", current_locale(), name=row.name))
    return ResponseModel(data=ProviderOut.model_validate(service.to_out(row)))


@router.patch("/{provider_id}/selected", summary="Toggle active (enabling one deactivates the rest)")
def set_provider_selected(
    provider_id: str,
    selected: bool,
    request: Request,
    db: Session = Depends(get_db),
    current: object = Depends(require_roles("super")),
) -> ResponseModel:
    row = service.set_selected(db, provider_id, selected)
    log_operation(
        db,
        request,
        current,
        target=provider_id,
        detail=translate("audit.provider.enable" if selected else "audit.provider.disable", current_locale(), name=row.name),
    )
    return ResponseModel(
        message=translate("ok.switched", current_locale()), data=ProviderOut.model_validate(service.to_out(row))
    )
