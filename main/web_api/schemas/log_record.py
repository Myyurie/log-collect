# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Log record output structures.

The list returns only a content preview (first 30 characters); the full text is fetched via the detail endpoint.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class LogRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    project_name: str | None = None
    file_id: str
    rule_id: str | None = None
    classification_id: str | None = None
    timestamp: datetime
    collected_at: datetime | None = None
    level: str
    level_value: int
    content: str
    message: str | None = None
    filename: str | None = None
    extra: str | None = None


class IntegratedLogsOut(BaseModel):
    """Integrated view: full-content items, distinct file list, and whether the limit clipped the result."""

    total: int
    truncated: bool
    limit: int
    files: list[str]
    items: list[LogRecordOut]
