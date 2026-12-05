# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Project model."""

import uuid
from datetime import datetime

from sqlalchemy import Column

from clickhouse_sqlalchemy.engines import ReplacingMergeTree
from clickhouse_sqlalchemy.types import DateTime, Int64, Nullable, String, UInt64, UInt8

from models.base import AutoIDMixin, Base


class Project(AutoIDMixin, Base):
    __tablename__ = "project"

    name = Column(String)  # Project name
    root_path = Column(String)  # The project's log root directory path (empty when source_type=container)
    # Collection source: file=host log directory / container=Docker container logs (via docker-api)
    # Cannot be changed after creation (the collection cursor and rule semantics are completely different)
    source_type = Column(String, default="file")
    description = Column(Nullable(String))  # Project description
    enabled = Column(UInt8, default=1)  # Whether enabled
    init_load = Column(UInt8, default=0)  # Whether to load historical logs on startup initialization: 1=load (incremental read if cursor exists, full read if not), 0=jump the cursor directly to the current end
    # Container type: max number of historical entries to backfill on first collection (docker logs tail).
    # Ignored for the file type.
    init_load_max = Column(Int64, default=0)
    version = Column(UInt64, default=0)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)

    __table_args__ = (
        ReplacingMergeTree(version="version", order_by=["id"]),
        {"implicit_returning": False},
    )
