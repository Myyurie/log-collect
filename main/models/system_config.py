# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""System config table: a single row with a fixed primary key, storing platform-level settings (currently the log retention period).

Modeled after app_heartbeat: ReplacingMergeTree + a fixed primary key constant; changes insert a new version row,
and reads take the latest by version. log_retention_days of 0 means no cleanup (default).
"""

from datetime import datetime

from sqlalchemy import Column

from clickhouse_sqlalchemy.engines import ReplacingMergeTree
from clickhouse_sqlalchemy.types import DateTime, String, UInt16, UInt64

from models.base import Base

SYSTEM_CONFIG_ID = "system"


class SystemConfig(Base):
    __tablename__ = "system_config"

    id = Column(String, primary_key=True)
    log_retention_days = Column(UInt16, default=0)  # 0 = no cleanup
    version = Column(UInt64, default=0)
    updated_at = Column(DateTime, default=datetime.now)

    __table_args__ = (
        ReplacingMergeTree(version="version", order_by=["id"]),
        {"implicit_returning": False},
    )

    def __init__(self, **kwargs) -> None:
        kwargs.setdefault("id", SYSTEM_CONFIG_ID)
        super().__init__(**kwargs)
