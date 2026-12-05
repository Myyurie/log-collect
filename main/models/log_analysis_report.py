# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Log analysis report model: the filter conditions, status, and final grouped report of an analysis task.

A background thread rewrites the same record, so it must be ReplacingMergeTree with an incrementing version,
and reads always use FINAL for deduplication (the base class handles this automatically based on the table engine).
The user's filter conditions are stored as snapshot fields, so that after a page refresh they can be queried back by
"current account + analyzing" and refilled as-is.
"""

from datetime import datetime

from sqlalchemy import Column

from clickhouse_sqlalchemy.engines import ReplacingMergeTree
from clickhouse_sqlalchemy.types import DateTime, Int32, Nullable, String, UInt64

from models.base import AutoIDMixin, Base


class LogAnalysisReport(AutoIDMixin, Base):
    __tablename__ = "log_analysis_report"

    admin_id = Column(String)  # The admin who initiated the analysis, used for "find the record currently being generated for this account"
    project_id = Column(String)
    start_time = Column(Nullable(DateTime))  # Log time range (to the second)
    end_time = Column(Nullable(DateTime))
    levels = Column(String)  # Log level multi-select, comma-separated, e.g. "error,warn"
    keywords = Column(Nullable(String))  # Multiple groups of log keywords (JSON array); all must match to be analyzed

    status = Column(String)  # See consts/analysis_const.py
    error_message = Column(Nullable(String))  # Failure reason
    total_logs = Column(Int32, default=0)  # Number of log entries analyzed
    sampled_logs = Column(Int32, default=0)  # Number of samples sent for feature extraction
    group_count = Column(Int32, default=0)  # Number of problem groups merged
    report_json = Column(Nullable(String))  # Grouped report (JSON string array)

    version = Column(UInt64, default=0)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)
    finished_at = Column(Nullable(DateTime))

    __table_args__ = (
        ReplacingMergeTree(version="version", order_by=["id"]),
        {"implicit_returning": False},
    )
