# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Log file model: a specific log file collected under a directory."""

import uuid
from datetime import datetime

from sqlalchemy import Column

from clickhouse_sqlalchemy.engines import ReplacingMergeTree
from clickhouse_sqlalchemy.types import DateTime, Nullable, String, UInt64, UInt8

from models.base import AutoIDMixin, Base


class LogFile(AutoIDMixin, Base):
    __tablename__ = "log_file"

    project_id = Column(String)
    path = Column(String)  # Full file path
    filename = Column(String)  # File name
    filename_pattern = Column(Nullable(String))  # Filename filter regex
    enable = Column(UInt8, default=1)
    last_position = Column(UInt64, default=0)  # Incremental collection cursor (byte offset)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)
    version = Column(UInt64, default=0)  # Row version number, +1 each time a new row is inserted on change

    __table_args__ = (
        ReplacingMergeTree(version="version", order_by=["id"]),
        {"implicit_returning": False},
    )
