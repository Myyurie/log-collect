# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Admin operation log model: records write operations."""

from datetime import datetime

from sqlalchemy import Column, text

from clickhouse_sqlalchemy.engines import MergeTree
from clickhouse_sqlalchemy.types import DateTime, Nullable, String, UInt8

from models.base import AutoIDMixin, Base


class AdminOperationLog(AutoIDMixin, Base):
    __tablename__ = "admin_operation_log"

    admin_id = Column(String)
    username = Column(Nullable(String))
    method = Column(Nullable(String))  # HTTP method
    path = Column(Nullable(String))  # Request path
    target = Column(Nullable(String))  # Operated object (e.g. project_id / user_id)
    detail = Column(Nullable(String))  # Additional explanation JSON
    ip = Column(Nullable(String))
    success = Column(UInt8, default=1)
    created_at = Column(DateTime, default=datetime.now)

    __table_args__ = (
        MergeTree(
            order_by=["admin_id", "created_at", "id"],
            partition_by=text("toYYYYMM(created_at)"),
        ),
        {"implicit_returning": False},
    )
