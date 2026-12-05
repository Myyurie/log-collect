# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""System config business: read/write platform-level config (log retention period)."""

from sqlalchemy.orm import Session

from web_api.crud.system_config_crud import system_config_crud

DEFAULT_RETENTION_DAYS = 0  # no cleanup by default


def get_config(db: Session) -> dict:
    """Read the current config; no row is treated as default (no cleanup)."""
    row = system_config_crud.get(db)
    days = int(row.log_retention_days or 0) if row is not None else DEFAULT_RETENTION_DAYS
    return {"log_retention_days": days}


def update_config(db: Session, log_retention_days: int) -> dict:
    system_config_crud.save(db, log_retention_days=int(log_retention_days))
    return get_config(db)


def get_retention_days(db: Session) -> int:
    """For the cleanup thread only: current retention days, 0 means no cleanup."""
    return get_config(db)["log_retention_days"]
