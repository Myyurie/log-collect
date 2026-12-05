# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""LLM provider business: CRUD, fetching the model list, switching the active provider.

When fetching the model list / doing AI analysis later, the provider config is handed to the core/llm
adapter to build requests; this layer does not care about the differences among API formats.
"""

import json

from sqlalchemy.orm import Session

from core import llm_crypto
from core.llm import get_client
from core.llm.base import LLMError
from core.llm.factory import supported_formats
from models.llm_provider import LLMProvider

from web_api.crud.llm_provider_crud import provider_crud
from web_api.schemas.llm_provider import FetchModelsRequest, ProviderCreate, ProviderUpdate
from web_api.utils.errors import NotFoundError, WebAPIError


def get(db: Session, provider_id: str) -> LLMProvider:
    row = provider_crud.get(db, provider_id)
    if row is None:
        raise NotFoundError("error.not_found.provider")
    return row


def list_providers(
    db: Session,
    *,
    skip: int = 0,
    limit: int = 20,
    keyword: str | None = None,
    enabled: bool | None = True,
) -> tuple[list[LLMProvider], int]:
    return provider_crud.list(db, skip=skip, limit=limit, keyword=keyword, enabled=enabled)


def _check_name(db: Session, name: str, exclude_id: str | None = None) -> None:
    if provider_crud.exists_by_name(db, name, exclude_id):
        raise WebAPIError("error.provider.name_exists", name=name)


def _check_format(api_format: str) -> None:
    if api_format not in supported_formats():
        raise WebAPIError("error.llm.unsupported_format", format=api_format)


def create(db: Session, req: ProviderCreate) -> LLMProvider:
    _check_format(req.api_format)
    _check_name(db, req.name)
    # When there is no active provider yet and a model was selected this time, the new one takes effect directly, saving a manual toggle step
    auto_select = bool(req.selected_model) and provider_crud.get_selected(db) is None
    return provider_crud.create(
        db,
        {
            "name": req.name,
            "base_url": req.base_url.rstrip("/"),
            "api_format": req.api_format,
            "api_key": req.api_key,
            "model_list": req.model_list,
            "selected_model": req.selected_model,
            "enabled": req.enabled,
            "selected": auto_select,
        },
    )


def update(db: Session, provider_id: str, req: ProviderUpdate) -> LLMProvider:
    row = get(db, provider_id)
    data = req.model_dump(exclude_unset=True)
    if data.get("api_format"):
        _check_format(data["api_format"])
    if data.get("name") and data["name"] != row.name:
        _check_name(db, data["name"], exclude_id=provider_id)
    if "base_url" in data and data["base_url"]:
        data["base_url"] = data["base_url"].rstrip("/")
    # Two behaviors when api_key is unchanged: the frontend echoes back the mask, or does not send the field at all.
    # The mask contains `*`, real keys do not; discard it based on that, avoiding writing the mask into the DB.
    if "api_key" in data and (not data["api_key"] or "*" in data["api_key"]):
        data.pop("api_key")
    if "selected_model" in data and data["selected_model"] and row.selected:
        # The active provider changes models; verify the new model is in the list, avoiding a silent 404 at runtime.
        # When this request sends model_list at the same time, the new list wins (the frontend's "fetch model list then select" is a single submit)
        if "model_list" in data and data["model_list"] is not None:
            models = data["model_list"]
        else:
            try:
                models = json.loads(row.model_list) if row.model_list else []
            except (json.JSONDecodeError, TypeError):
                models = []
        if data["selected_model"] not in models:
            raise WebAPIError("error.provider.model_not_in_list", model=data['selected_model'])
    return provider_crud.update(db, row, data)


def remove(db: Session, provider_id: str) -> LLMProvider:
    """Soft delete: set enabled to 0; the row is retained and can be restored; deleting an active provider also deactivates it."""
    row = get(db, provider_id)
    return provider_crud.update(db, row, {"selected": False, "enabled": False})


def restore(db: Session, provider_id: str) -> LLMProvider:
    row = get(db, provider_id)
    return provider_crud.set_enabled(db, row, True)


def set_selected(db: Session, provider_id: str, selected: bool) -> LLMProvider:
    """switch toggle: before activating, a model must already be selected, otherwise AI analysis calls have no model available."""
    row = get(db, provider_id)
    if selected and not row.selected_model:
        raise WebAPIError("error.provider.select_model_first")
    return provider_crud.set_selected(db, row, selected)


def fetch_models(db: Session, req: FetchModelsRequest) -> list[str]:
    """Fetch the model list during add/edit using the connection info from the form; the config need not be saved to select a model.

    Key source: if the request provides a non-mask api_key use it; otherwise look up the row's key by provider_id
    and decrypt it—during editing the frontend only receives the mask, and the mask cannot be used to request the upstream.
    """
    _check_format(req.api_format)
    api_key = _resolve_api_key(db, req)
    client = get_client(
        type(
            "TempProvider",
            (),
            {
                "base_url": req.base_url.rstrip("/"),
                "api_format": req.api_format,
                "api_key": api_key,
            },
        )()
    )
    try:
        return client.list_models()
    except LLMError as exc:
        raise WebAPIError("error.provider.fetch_models_failed", error=str(exc)) from exc


def _resolve_api_key(db: Session, req: FetchModelsRequest) -> str:
    """Get the plaintext key to use for fetching models. Falls back to the stored value when it is a mask or missing."""
    submitted = (req.api_key or "").strip()
    if submitted and "*" not in submitted:
        return submitted
    if not req.provider_id:
        raise WebAPIError("error.provider.no_api_key")
    row = provider_crud.get(db, req.provider_id)
    if row is None:
        raise WebAPIError("error.provider.not_found_for_key")
    try:
        plain = llm_crypto.decrypt(row.api_key or "")
    except ValueError as exc:
        raise WebAPIError("error.provider.key_undecryptable") from exc
    if not plain:
        raise WebAPIError("error.provider.no_saved_key")
    return plain


def to_out(row: LLMProvider) -> dict:
    """ORM -> output dict, model_list deserialized; api_key masked after decryption, plaintext not returned.

    The frontend receives a mask when editing; on submit, if api_key still equals the mask the update is skipped
    (see the check in update), avoiding writing the mask back into the DB as a new key.
    """
    try:
        plain_key = llm_crypto.decrypt(row.api_key or "")
    except ValueError:
        # The key file was replaced: old ciphertext cannot be decrypted, so only prompt the user to re-enter it
        plain_key = ""
    try:
        models = json.loads(row.model_list) if row.model_list else []
    except (json.JSONDecodeError, TypeError):
        models = []
    if not isinstance(models, list):
        models = []
    return {
        "id": row.id,
        "name": row.name,
        "base_url": row.base_url,
        "api_format": row.api_format,
        "api_key": llm_crypto.mask(plain_key),
        "model_list": models,
        "selected_model": row.selected_model or "",
        "selected": row.selected,
        "enabled": row.enabled,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
    }
