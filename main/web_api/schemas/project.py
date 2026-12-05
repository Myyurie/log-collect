# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Project structures: create/update input, query output.

Projects come from two source types (`source_type`, immutable after creation):
- `file`: collects a host log directory; the rule engine (RuleEnginePayload) is submitted with the project
- `container`: collects container logs via docker-api; the container name and stream levels are in the `container` field,
  and the rule engine does not apply (timestamp and framing are both provided by docker)
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from consts.level_const import LEVEL_VALUES
from i18n.catalog import translate
from i18n.context import current_locale
from web_api.schemas.rule_engine import RuleEngineOut, RuleEnginePayload

SourceType = Literal["file", "container"]


class ContainerPayload(BaseModel):
    """Collection configuration for the container type."""

    container_name: str = Field(min_length=1, max_length=128)
    # Default level when no classification matches, separated by stream type
    stdout_level: str | None = Field(default=None, max_length=32)
    stderr_level: str | None = Field(default=None, max_length=32)

    @field_validator("stdout_level", "stderr_level")
    @classmethod
    def _check_level(cls, value: str | None) -> str | None:
        if value and value not in LEVEL_VALUES:
            raise ValueError(translate("error.classification.level_invalid", current_locale(), value=value))
        return value


class ContainerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    container_name: str
    stdout_level: str | None = None
    stderr_level: str | None = None
    last_ns: int = 0
    enabled: int = 1


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    source_type: SourceType = "file"
    # Required for file type; ignored for container type
    root_path: str | None = Field(default=None, max_length=512)
    description: str | None = Field(default=None, max_length=500)
    init_load: bool = False
    # Container type: max historical entries to backfill on first collection; ignored for file type
    init_load_max: int = Field(default=0, ge=0, le=1_000_000)
    rule_engine: RuleEnginePayload | None = None
    container: ContainerPayload | None = None

    @model_validator(mode="after")
    def _check_source(self) -> "ProjectCreate":
        if self.source_type == "file":
            if not (self.root_path or "").strip():
                raise ValueError(translate("error.validation.project_root_required", current_locale()))
            if self.container is not None:
                raise ValueError(translate("error.validation.project_no_container", current_locale()))
        else:
            if self.container is None:
                raise ValueError(translate("error.validation.project_container_required", current_locale()))
            if self.rule_engine is not None and self.rule_engine.model_fields_set:
                raise ValueError(translate("error.validation.project_no_rule_engine", current_locale()))
        return self


class ProjectUpdate(BaseModel):
    """PATCH semantics: only submitted fields are updated.

    `source_type` does not accept modification: collection cursors and rule semantics are completely different, so changing
    the type requires deleting and recreating. rule_engine is an exception (file type only):
    - not sent (exclude_unset) -> rules left untouched
    - sent {} -> clear rules (soft delete)
    - sent {...} -> create or overwrite rules
    """

    name: str | None = Field(default=None, min_length=1, max_length=64)
    # Only used to detect requests that "attempt to change the type"; ignored if same as current value, error if different
    source_type: SourceType | None = None
    root_path: str | None = Field(default=None, max_length=512)
    description: str | None = Field(default=None, max_length=500)
    init_load: bool | None = None
    init_load_max: int | None = Field(default=None, ge=0, le=1_000_000)
    enabled: bool | None = None
    rule_engine: RuleEnginePayload | None = None
    container: ContainerPayload | None = None


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    source_type: str = "file"
    root_path: str | None = None
    description: str | None = None
    enabled: int
    init_load: int
    init_load_max: int = 0
    rule_engine: RuleEngineOut | None = None  # filled by service layer
    container: ContainerOut | None = None  # filled by service layer (container type only)
    created_at: datetime | None = None
    updated_at: datetime | None = None
    # Stats: for file type, the number of files matching the current rule; for container type, -1 (frontend shows `/`)
    file_count: int = 0
    last_active_at: datetime | None = None


class ProjectFileOut(BaseModel):
    """Project monitored file details (shown after clicking the count in the project list)."""

    id: str
    filename: str
    host_path: str  # Real host path
    updated_at: datetime | None = None
    record_count: int = 0
