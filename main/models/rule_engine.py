# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Rule engine model: defines "how to parse a certain type of log".

The rule engine answers four questions, all freely configured by the user:
1. Filename filter   —— filename_pattern: which log files this rule applies to (regex).
2. How logs are split —— split_pattern: split the file content into individual logs (regex).
3. Where the date comes from —— always extracted from the log segment content.
4. How the date is parsed —— date_formats: multiple strptime formats, tried in order.
   The extraction regex is derived automatically from the format; users aren't required to hand-write regexes.

An empty date_formats means "use all system default formats" (equivalent to selecting all in the frontend).

Only defines parsing rules; does not participate in level determination (that is handled by LogClassification).
"""

import json
import uuid
from datetime import datetime

from sqlalchemy import Column

from clickhouse_sqlalchemy.engines import ReplacingMergeTree
from clickhouse_sqlalchemy.types import DateTime, Int32, Nullable, String, UInt64, UInt8

from models.base import AutoIDMixin, Base


class RuleEngine(AutoIDMixin, Base):
    __tablename__ = "rule_engine"

    project_id = Column(String)
    name = Column(String)

    # Filename filter regex: only files matching this regex are subject to this rule
    filename_pattern = Column(Nullable(String))

    # Log split regex: used to split the file content into individual log entries
    split_pattern = Column(Nullable(String))

    # Date format list (JSON array string, e.g. ["%Y-%m-%d %H:%M:%S", ...]).
    # The extraction regex is derived from the format; see core/date_format_map.py.
    # Empty/absent = use all system default formats (common_formats).
    date_formats = Column(Nullable(String))

    # Smart date-from-filename toggle (UInt8 0/1). When on, if the log body has no full
    # date, the date is inferred from the file path/filename (built-in formats).
    smart_date_enabled = Column(UInt8, default=0)
    # Optional custom date format (strptime) used to extract the date from the whole
    # file path; only takes effect when smart_date_enabled is off and it is non-empty.
    path_date_format = Column(Nullable(String))

    timezone = Column(Nullable(String))  # Log timezone, e.g. Asia/Shanghai
    default_level = Column(Nullable(String))  # Default level when the level cannot be determined, e.g. info

    priority = Column(Int32, default=0)  # Rule priority; when multiple rules match, the highest wins
    enabled = Column(UInt8, default=1)
    version = Column(UInt64, default=0)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)

    @property
    def date_formats_list(self) -> list[str]:
        """Deserialize date_formats; treat any bad data as an empty list and fall back to the legacy parsing path."""
        raw = self.date_formats
        if not raw:
            return []
        try:
            data = json.loads(raw)
        except (TypeError, ValueError):
            return []
        if not isinstance(data, list):
            return []
        return [str(item) for item in data if str(item).strip()]

    __table_args__ = (
        ReplacingMergeTree(version="version", order_by=["project_id", "id"]),
        {"implicit_returning": False},
    )
