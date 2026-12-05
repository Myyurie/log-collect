# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Notification model: alert notification records."""

import uuid
from datetime import datetime

from sqlalchemy import Column, text

from clickhouse_sqlalchemy.engines import MergeTree
from clickhouse_sqlalchemy.types import DateTime, Nullable, String

from models.base import AutoIDMixin, Base


class Notification(AutoIDMixin, Base):
    __tablename__ = "notification"

    project_id = Column(String)
    channel_id = Column(Nullable(String))  # Notification channel ID
    config_id = Column(Nullable(String), default="")  # ID of the config that triggered this notification
    error_key = Column(Nullable(String), default="")  # Error content fingerprint (first 16 chars of content MD5); empty for aggregated notifications
    title = Column(Nullable(String))
    content = Column(Nullable(String))
    level = Column(Nullable(String))  # Alert level
    status = Column(Nullable(String))  # pending / sent / failed
    error = Column(Nullable(String))  # Send failure reason
    created_at = Column(DateTime, default=datetime.now)
    sent_at = Column(Nullable(DateTime))

    __table_args__ = (
        MergeTree(
            order_by=["project_id", "created_at", "id"],
            partition_by=text("toYYYYMM(created_at)"),
        ),
        {"implicit_returning": False},
    )
