# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Notification channel model: push channels such as DingTalk, generic Webhook, etc."""

import uuid
from datetime import datetime

from sqlalchemy import Column

from clickhouse_sqlalchemy.engines import ReplacingMergeTree
from clickhouse_sqlalchemy.types import DateTime, String, UInt64, UInt8

from models.base import AutoIDMixin, Base


class NotificationChannel(AutoIDMixin, Base):
    __tablename__ = "notification_channel"

    name = Column(String)
    type = Column(String)  # dingtalk / webhook / email
    config = Column(String)  # Channel config (JSON string)
    enabled = Column(UInt8, default=1)
    version = Column(UInt64, default=0)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)

    __table_args__ = (
        ReplacingMergeTree(version="version", order_by=["id"]),
        {"implicit_returning": False},
    )
