# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Collector process heartbeat table: a single row with a fixed primary key, letting the admin platform judge whether the app collector process is alive.

Why this table: web_api and app are two independent processes, and web_api cannot directly see whether app is alive.
We initially considered reading the mtime of logs/app.log, but that file is written by web_api itself (core/database.py's
init_db also uses the default app.log), which would cause false positives — so we switched to a dedicated heartbeat row.

Uses ReplacingMergeTree + a fixed primary key constant: each heartbeat is a new version of the same-key row,
and after background merge only the latest row remains, so it doesn't grow unbounded.
"""

from datetime import datetime

from sqlalchemy import Column

from clickhouse_sqlalchemy.engines import ReplacingMergeTree
from clickhouse_sqlalchemy.types import DateTime, Int64, String, UInt64

from consts.heartbeat_const import HEARTBEAT_ID
from models.base import Base


class AppHeartbeat(Base):
    __tablename__ = "app_heartbeat"

    id = Column(String, primary_key=True)
    updated_at = Column(DateTime)  # Time of the most recent heartbeat
    # Collection phase: init=initial scan in progress (the collector hasn't started yet), running=normal collection.
    # New columns are only added, never changed; old data with an empty string is treated as running (see overview_service).
    phase = Column(String)
    # Collection latency (milliseconds): the maximum wait for a new log from landing on disk to being discovered by the collector.
    # The native backend is close to 0; the polling backend is roughly "interval + one traversal pass".
    latency_ms = Column(Int64, default=0)
    version = Column(UInt64, default=0)  # Uses a millisecond timestamp to ensure monotonic increase

    __table_args__ = (
        ReplacingMergeTree(version="version", order_by=["id"]),
        {"implicit_returning": False},
    )

    def __init__(self, **kwargs) -> None:
        # Unlike AutoIDMixin: the primary key is deliberately fixed to a constant, no uuid
        kwargs.setdefault("id", HEARTBEAT_ID)
        super().__init__(**kwargs)
