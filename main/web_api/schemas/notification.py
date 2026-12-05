# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Notification structures: create/update input, query output for channels and configs.

The channel type is a fixed enum shared identically by both ends (see consts/channel_const.py);
valid values are validated by the service layer via registered channel implementations; here only a length constraint is applied.
"""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from consts.level_const import LEVEL_VALUES

Level = Literal["debug", "info", "warn", "error"]


# ---------- Notification channels ----------


class ChannelCreate(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    type: str = Field(min_length=1, max_length=32)
    config: dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True


class ChannelUpdate(BaseModel):
    """PATCH semantics: only submitted fields are updated. type cannot be changed."""

    name: str | None = Field(default=None, min_length=1, max_length=64)
    config: dict[str, Any] | None = None
    enabled: bool | None = None


class ChannelTestRequest(BaseModel):
    """Test channel config: actually send a test message using the type + config from the form (which may not yet be saved)."""

    type: str = Field(min_length=1, max_length=32)
    config: dict[str, Any] = Field(default_factory=dict)


class ChannelOut(BaseModel):
    id: str
    name: str
    type: str
    config: dict[str, Any] = Field(default_factory=dict)  # deserialized by service layer
    enabled: int
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ChannelOption(BaseModel):
    """Channel type option (getOptions); value is the channel type, not the channel id."""

    value: str
    label: str
    desc: str = ""
    icon: str = "Bell"


# ---------- Notification configs ----------


class ConfigCreate(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    project_ids: list[str] = Field(min_length=1)
    channel_id: str = Field(min_length=1)
    levels: list[Level] = Field(min_length=1)
    interval_minutes: int = Field(default=30, ge=1, le=10080)
    dedup_by_error: bool = False
    enabled: bool = True
    active: bool = True

    @field_validator("levels")
    @classmethod
    def _dedup_levels(cls, v: list[str]) -> list[str]:
        """Deduplicate and sort by ascending severity; the frontend multi-select order is not fixed."""
        return sorted(set(v), key=LEVEL_VALUES.get)


class ConfigUpdate(BaseModel):
    """PATCH semantics: only submitted fields are updated."""

    name: str | None = Field(default=None, min_length=1, max_length=64)
    project_ids: list[str] | None = Field(default=None, min_length=1)
    channel_id: str | None = Field(default=None, min_length=1)
    levels: list[Level] | None = Field(default=None, min_length=1)
    interval_minutes: int | None = Field(default=None, ge=1, le=10080)
    dedup_by_error: bool | None = None
    enabled: bool | None = None
    active: bool | None = None

    @field_validator("levels")
    @classmethod
    def _dedup_levels(cls, v: list[str] | None) -> list[str] | None:
        if v is None:
            return None
        return sorted(set(v), key=LEVEL_VALUES.get)


class ConfigOut(BaseModel):
    id: str
    name: str
    project_ids: list[str] = Field(default_factory=list)
    project_names: list[str] = Field(default_factory=list)  # filled by service layer
    channel_id: str
    channel_name: str | None = None  # filled by service layer
    channel_type: str | None = None  # filled by service layer
    levels: list[str] = Field(default_factory=list)
    interval_minutes: int
    dedup_by_error: int
    enabled: int
    active: int
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ConfigSetOptions(BaseModel):
    """All options fetched at once by the notification config page: projects / channels / levels."""

    projects: list[dict[str, str]] = Field(default_factory=list)
    channels: list[dict[str, str]] = Field(default_factory=list)
    levels: list[str] = Field(default_factory=list)
    default_interval_minutes: int = 30
