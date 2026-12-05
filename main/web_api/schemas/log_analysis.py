# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Log analysis report structures: filter conditions, status, grouping results."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from i18n.catalog import translate
from i18n.context import current_locale


class AnalysisStartRequest(BaseModel):
    """Start analysis: project + time range (to the second) + log level (multi-select) are all required, keywords optional."""

    project_id: str = Field(min_length=1)
    start_time: datetime
    end_time: datetime
    levels: list[Literal["debug", "info", "warn", "error"]] = Field(min_length=1)
    # Multiple keyword groups: any group matching is sufficient (OR); empty means no restriction
    keywords: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("levels")
    @classmethod
    def _dedupe_levels(cls, value: list[str]) -> list[str]:
        # Deduplicate preserving order: repeatedly checking the same level should not produce duplicate conditions
        return list(dict.fromkeys(value))

    @field_validator("keywords")
    @classmethod
    def _clean_keywords(cls, value: list[str]) -> list[str]:
        # Strip whitespace, drop empty strings, deduplicate preserving order
        cleaned = [kw.strip() for kw in value if kw and kw.strip()]
        return list(dict.fromkeys(cleaned))

    @model_validator(mode="after")
    def _check_range(self) -> "AnalysisStartRequest":
        if self.start_time > self.end_time:
            raise ValueError(translate("error.validation.time_range", current_locale()))
        return self


class AnalysisGroupOut(BaseModel):
    """A group of same-root-cause issues: representative log + AI root-cause conclusion.

    Only the id of one representative log is kept, avoiding stuffing all log ids / summaries of the whole group into the report;
    the total count within the group is represented by count.
    """

    group_no: int
    features: list[dict[str, Any]] = Field(default_factory=list)  # [{name, value}] shown on hover
    cause: str  # Problem cause analysis (Markdown)
    solution: str  # Solution (Markdown)
    count: int  # Number of logs in this group
    sample_log_id: str | None = None  # Representative log id (click to view details)
    sample_content: str = ""  # Representative log summary (first few characters), used for list display
    sample_level: str = "error"
    sample_timestamp: datetime | None = None
    agent_prompt: str = ""  # Prompt that can be pasted directly into an AI coding tool (assembled by the backend)


class AnalysisReportOut(BaseModel):
    """Report output: filter snapshot + status + progress + grouping results."""

    id: str
    project_id: str
    admin_id: str = ""
    creator_name: str = ""  # Creator nickname
    start_time: datetime | None = None
    end_time: datetime | None = None
    levels: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    status: Literal["running", "done", "failed"]
    error_message: str | None = None
    total_logs: int = 0
    sampled_logs: int = 0
    group_count: int = 0
    groups: list[AnalysisGroupOut] = Field(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None
    finished_at: datetime | None = None


class AnalysisPreviewOut(BaseModel):
    """Log preview: several latest logs displayed in the top-right folded page tabs."""

    total: int = 0
    logs: list[dict[str, Any]] = Field(default_factory=list)
    # Single-analysis limit: when exceeded, the frontend prompts that only the first N logs will be analyzed
    max_analysable: int = 0
