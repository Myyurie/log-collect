# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Notification config model: alert levels, notification frequency, dedup toggle, bound channels and projects."""

from datetime import datetime

from sqlalchemy import Column

from clickhouse_sqlalchemy.engines import ReplacingMergeTree
from clickhouse_sqlalchemy.types import Array, DateTime, String, UInt32, UInt64, UInt8

from models.base import AutoIDMixin, Base


class NotificationConfig(AutoIDMixin, Base):
    __tablename__ = "notification_config"

    name = Column(String)  # Config name
    project_ids = Column(Array(String))  # Bound project ID list (many-to-many)
    channel_id = Column(String)  # Notification channel ID (notification_channel.id)
    levels = Column(Array(String))  # Notification levels (multi-select: debug/info/warn/error); notify when a log level matches any of them
    interval_minutes = Column(UInt32, default=30)  # Rate limit: notify at most once every N minutes
    dedup_by_error = Column(UInt8, default=0)  # 1=rate-limit by [config+project+error]; 0=by [config+project]
    # enabled: deletion flag (0=soft-deleted, hidden from list by default); active: enabled/disabled (0=pause notifications, still shown)
    enabled = Column(UInt8, default=1)
    active = Column(UInt8, default=1)
    version = Column(UInt64, default=1)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)

    __table_args__ = (
        ReplacingMergeTree(version="version", order_by=["id"]),
        {"implicit_returning": False},
    )
