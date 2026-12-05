# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""LLM provider structures: create/update input, query output.

Valid api_format values are validated by the service layer via the core/llm factory registry;
here only a length constraint is applied (same approach as the notification channel type).
"""

from datetime import datetime

from pydantic import BaseModel, Field

from consts.llm_const import API_FORMAT_META, api_format_meta


class ProviderCreate(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    base_url: str = Field(min_length=1, max_length=512)
    api_format: str = Field(min_length=1, max_length=32)
    api_key: str = Field(min_length=1, max_length=512)
    model_list: list[str] = Field(default_factory=list)
    selected_model: str = Field(default="", max_length=128)
    enabled: bool = True


class ProviderUpdate(BaseModel):
    """PATCH semantics: only submitted fields are updated."""

    name: str | None = Field(default=None, min_length=1, max_length=64)
    base_url: str | None = Field(default=None, min_length=1, max_length=512)
    api_format: str | None = Field(default=None, min_length=1, max_length=32)
    api_key: str | None = Field(default=None, min_length=1, max_length=512)
    model_list: list[str] | None = None
    selected_model: str | None = Field(default=None, max_length=128)


class ProviderOut(BaseModel):
    id: str
    name: str
    base_url: str
    api_format: str
    api_key: str  # Masked (e.g. sk-a********mnop); plaintext never leaves the server
    model_list: list[str] = Field(default_factory=list)  # deserialized by service layer
    selected_model: str
    selected: int
    enabled: int
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ProviderFormatOption(BaseModel):
    """API format option (getOptions); value is api_format, not provider id."""

    value: str
    label: str
    desc: str = ""
    base_url_hint: str = ""


class FetchModelsRequest(BaseModel):
    """Fetch model list during add/edit: the config may not be saved yet; submit the connection info from the form directly.

    provider_id is used for the "key unchanged while editing" scenario: the frontend receives a mask,
    and the plaintext actually needed must be decrypted server-side from the database. Not sending api_key takes this path.
    """

    base_url: str = Field(min_length=1, max_length=512)
    api_format: str = Field(min_length=1, max_length=32)
    api_key: str | None = Field(default=None, max_length=512)
    provider_id: str | None = None


def format_options() -> list[ProviderFormatOption]:
    return [ProviderFormatOption(**api_format_meta(fmt)) for fmt in API_FORMAT_META]
