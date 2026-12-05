# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Container collection registry table: one record = one container to collect for a project.

Only takes effect for projects with project.source_type = container.
The cursor uses a nanosecond unix timestamp (Int64) instead of a byte offset:
docker logs' `since` only accepts unix seconds (with up to 9 decimal places),
so "the timestamp of the last row written to the DB + 1ns" works exactly as the starting point for the next follow.
"""

from datetime import datetime

from sqlalchemy import Column

from clickhouse_sqlalchemy.engines import ReplacingMergeTree
from clickhouse_sqlalchemy.types import DateTime, Int64, Nullable, String, UInt64, UInt8

from models.base import AutoIDMixin, Base


class ProjectContainer(AutoIDMixin, Base):
    __tablename__ = "project_container"

    project_id = Column(String)
    container_name = Column(String)  # Container name (docker Names with leading / stripped)

    # Default level: used when a log doesn't match any classification; split by stream type
    stdout_level = Column(Nullable(String))  # Defaults to the parsed stdout level
    stderr_level = Column(Nullable(String))  # Defaults to the parsed stderr level

    # Cursor: the nanosecond unix timestamp of the last successfully written log.
    # 0 = never collected; the first run starts from "init_load_max entries back from the current end".
    last_ns = Column(Int64, default=0)

    # Initialization entry-count cap used at registration time, for recording only; the actual value comes from project.init_load_max
    init_tail = Column(Int64, default=0)

    enabled = Column(UInt8, default=1)
    version = Column(UInt64, default=0)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)

    __table_args__ = (
        ReplacingMergeTree(version="version", order_by=["project_id", "id"]),
        {"implicit_returning": False},
    )
