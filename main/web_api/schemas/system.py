# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""System config structures: log retention period."""

from pydantic import BaseModel, Field


class SystemConfigOut(BaseModel):
    log_retention_days: int = 0


class SystemConfigUpdate(BaseModel):
    """Retention days: 0 means no cleanup; upper bound about 100 years to prevent mistakenly entering huge values."""

    log_retention_days: int = Field(ge=0, le=36500)
