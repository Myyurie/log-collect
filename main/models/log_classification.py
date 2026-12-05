# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Log classification model: defines "what level / category a log entry belongs to".

Users configure classification rules freely, answering two questions:
1. Which are error logs — classifications with level=error.
2. Which are just debug logs — classifications with level=debug (for recording only, no alerts).

Each classification matches log content via regex/keywords and, on a match, assigns a level (level + level_value).
When multiple classifications match, the one with the highest priority wins.
"""

import uuid
from datetime import datetime

from sqlalchemy import Column

from clickhouse_sqlalchemy.engines import ReplacingMergeTree
from clickhouse_sqlalchemy.types import DateTime, Int8, Int32, Nullable, String, UInt64, UInt8

from models.base import AutoIDMixin, Base


class LogClassification(AutoIDMixin, Base):
    __tablename__ = "log_classification"

    project_id = Column(String)
    rule_id = Column(Nullable(String))  # Optional: the associated rule engine ID

    name = Column(String)  # Classification name, e.g. "database connection error"
    category = Column(Nullable(String))  # Classification tag, e.g. database / access

    # Matching method: regex / keywords, at least one is required; if both are filled, both must match
    match_pattern = Column(Nullable(String))  # Match regex (nullable)
    keywords = Column(Nullable(String))  # Keyword list (newline- or comma-separated, nullable)
    # Internal keyword matching mode: any=any one matches (default) / all=all match
    keyword_mode = Column(String, default="any")

    # Level determination result
    level = Column(String)  # error / warn / info / debug ...
    level_value = Column(Int8)  # Numeric level, higher is more severe: debug=1 info=2 warn=3 error=4

    priority = Column(Int32, default=0)  # Classification priority; when multiple match, the highest wins
    enabled = Column(UInt8, default=1)
    version = Column(UInt64, default=0)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)

    __table_args__ = (
        ReplacingMergeTree(version="version", order_by=["id"]),
        {"implicit_returning": False},
    )
