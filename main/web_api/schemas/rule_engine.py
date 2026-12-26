# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Rule engine structures.

Project and rule engine are 1:1, and the rule is submitted together with the project:
- The `rule_engine` field in the project create/update input carries rule data
- Passing `{}` means clearing the rule (the backend soft-deletes existing rules)
"""

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator

from core.date_format_map import unsupported_directives
from core.timezone_options import is_valid_timezone
from consts.level_const import LEVEL_VALUES
from i18n.catalog import translate
from i18n.context import current_locale



class RuleEnginePayload(BaseModel):
    """Rule data submitted with the project. All fields are nullable: a project may be configured without rules first."""

    name: str = Field(default="Default Rule", max_length=64)
    filename_pattern: str | None = Field(default=None, max_length=512)
    split_pattern: str | None = Field(default=None, max_length=512)
    # Date format list: the extraction regex is derived by the backend from the format, tried in order.
    # Empty list = all system default formats (equivalent to selecting all on the frontend).
    date_formats: list[str] = Field(default_factory=list, max_length=20)
    # Smart date-from-filename: off by default. When on, missing body date is inferred from path/filename.
    smart_date_enabled: bool = False
    # Custom path-date format (strptime). Only effective when smart_date_enabled is off.
    path_date_format: str | None = Field(default=None, max_length=64)
    timezone: str | None = Field(default=None, max_length=64)
    default_level: str | None = Field(default=None, max_length=32)
    priority: int = 0

    @field_validator("date_formats", mode="before")
    @classmethod
    def _normalize_formats(cls, value) -> list[str]:
        """Allow null / comma-separated string / list; normalize into an empty-stripped list."""
        if value is None:
            return []
        if isinstance(value, str):
            parts = value.replace(",", "|").split("|")
            return [p.strip() for p in parts if p.strip()]
        return [str(v).strip() for v in value if str(v).strip()]

    @field_validator("date_formats")
    @classmethod
    def _check_formats(cls, value: list[str]) -> list[str]:
        """Each format must be able to derive a regex; otherwise error at save time rather than silently failing at runtime."""
        for fmt in value:
            if len(fmt) > 64:
                raise ValueError(translate("error.validation.format_too_long", current_locale(), fmt=fmt))
            missing = unsupported_directives(fmt)
            if missing:
                raise ValueError(
                    translate("error.validation.format_bad_directive", current_locale(), fmt=fmt, directives=", ".join(missing))
                )
        return value

    @field_validator("path_date_format")
    @classmethod
    def _check_path_date_format(cls, value: str | None) -> str | None:
        """Custom path date format: a valid date-bearing strptime format, or empty."""
        if not value:
            return None
        value = value.strip()
        if not value:
            return None
        if len(value) > 64:
            raise ValueError(translate("error.validation.format_too_long", current_locale(), fmt=value))
        missing = unsupported_directives(value)
        if missing:
            raise ValueError(
                translate("error.validation.format_bad_directive", current_locale(), fmt=value, directives=", ".join(missing))
            )
        return value

    @field_validator("timezone")
    @classmethod
    def _check_timezone(cls, value: str | None) -> str | None:
        """Timezone must come from the options issued by the backend (core/timezone_options.py); arbitrary strings are not accepted."""
        if value and not is_valid_timezone(value):
            raise ValueError(translate("error.validation.timezone_invalid", current_locale(), value=value))
        return value

    @field_validator("default_level")
    @classmethod
    def _check_level(cls, value: str | None) -> str | None:
        """The default level must come from the level system in consts/level_const.py."""
        if value and value not in LEVEL_VALUES:
            raise ValueError(translate("error.classification.level_invalid", current_locale(), value=value))
        return value


class RuleEngineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    name: str
    filename_pattern: str | None = None
    split_pattern: str | None = None
    date_formats: list[str] = Field(default_factory=list)
    smart_date_enabled: bool = False
    path_date_format: str | None = None
    timezone: str | None = None
    default_level: str | None = None
    priority: int
    enabled: int
    created_at: datetime | None = None
    updated_at: datetime | None = None
