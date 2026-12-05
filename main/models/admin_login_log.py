# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Admin login log model: records every login attempt."""

from datetime import datetime

from sqlalchemy import Column, text

from clickhouse_sqlalchemy.engines import MergeTree
from clickhouse_sqlalchemy.types import DateTime, Nullable, String, UInt8

from models.base import AutoIDMixin, Base


class AdminLoginLog(AutoIDMixin, Base):
    __tablename__ = "admin_login_log"

    username = Column(String)  # Submitted username (may not exist)
    admin_id = Column(Nullable(String))  # Matched admin ID; empty if not matched
    success = Column(UInt8, default=0)  # 1=success 0=failure
    ip = Column(Nullable(String))
    user_agent = Column(Nullable(String))
    message = Column(Nullable(String))  # Failure reason
    created_at = Column(DateTime, default=datetime.now)

    __table_args__ = (
        MergeTree(
            order_by=["username", "created_at", "id"],
            partition_by=text("toYYYYMM(created_at)"),
        ),
        {"implicit_returning": False},
    )
