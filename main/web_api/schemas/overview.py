# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Home overview output structures: a single endpoint returns all home page data at once."""

from datetime import datetime

from pydantic import BaseModel


class KpiOut(BaseModel):
    today_total: int  # Total logs today
    today_error: int  # Error count today
    today_warn: int  # Warn count today
    today_sent_notification: int  # Successful pushes today
    project_count: int  # Number of enabled projects
    monitored_files: int  # Log files currently monitored (within the scope of visible enabled projects)


class HealthOut(BaseModel):
    """Operational status.

    The two disk metrics must be kept separate: host_* is the **real** capacity of the disk where the project resides (reflecting real risk);
    ClickHouse runs inside a container, and its internal disk is the WSL2 virtual disk limit, far larger than the host's actual available space,
    so displaying it directly would cause serious misjudgment; therefore the endpoint returns only the host metric and does not use system.disks.
    """

    host_disk_path: str
    host_disk_total: int
    host_disk_free: int
    host_disk_used_percent: float
    ch_total_bytes: int  # Total ClickHouse usage (all databases)
    collector_running: bool  # Whether the log collection process is running (heartbeat check)
    collector_status: str  # Three states: running / init / stopped
    collector_latency_seconds: float  # Collection latency (seconds): max wait from new log landing on disk to being discovered
    cpu_percent: float  # Current CPU load
    cpu_cores: int  # Number of logical cores
    memory_used_percent: float
    memory_total: int
    memory_used: int


class TrendPointOut(BaseModel):
    time: datetime
    levels: dict[str, int]  # {debug, info, warn, error}


class ErrorLogOut(BaseModel):
    id: str
    project_id: str
    project_name: str  # Project name; falls back to project_id when the project is deleted or unregistered
    preview: str  # First few characters of the log content after flattening newlines
    timestamp: datetime


class NotificationOut(BaseModel):
    id: str
    title: str | None = None
    level: str | None = None
    status: str | None = None
    error: str | None = None
    created_at: datetime


class OverviewOut(BaseModel):
    collected_at: datetime
    kpi: KpiOut
    health: HealthOut
    trend: list[TrendPointOut]
    latest_errors: list[ErrorLogOut]
    latest_notifications: list[NotificationOut]
