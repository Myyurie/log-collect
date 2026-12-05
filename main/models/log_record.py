# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Log record model: structured logs after cleaning and classification."""

import uuid
from datetime import datetime

from sqlalchemy import Column, text

from clickhouse_sqlalchemy.engines import MergeTree
from clickhouse_sqlalchemy.types import DateTime, Int8, Nullable, String

from models.base import AutoIDMixin, Base


class LogRecord(AutoIDMixin, Base):
    __tablename__ = "log_record"

    project_id = Column(String)
    file_id = Column(String)
    rule_id = Column(Nullable(String))  # Matched rule engine ID
    classification_id = Column(Nullable(String))  # Matched log classification ID
    timestamp = Column(DateTime)  # The log's own time
    collected_at = Column(DateTime, default=datetime.now)  # Collection time
    level = Column(String)  # Level name (error/warn/info/debug)
    level_value = Column(Int8)  # Numeric level (higher is more severe)
    content = Column(String)  # Raw log content
    message = Column(Nullable(String))  # Cleaned message
    filename = Column(Nullable(String))
    extra = Column(Nullable(String))  # Extension field (JSON string)

    __table_args__ = (
        MergeTree(
            order_by=["project_id", "timestamp", "id"],
            partition_by=text("toYYYYMM(timestamp)"),
        ),
        {"implicit_returning": False},
    )
