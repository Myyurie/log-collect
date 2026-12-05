# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Home overview query layer.

This module is the only CRUD in the project that writes raw SQL directly with `text()`:
the home page's disk/DB-usage metrics can only query ClickHouse's system DB (system.disks, system.parts),
which are virtual tables with no ORM model to attach to.

Aggregate-type queries return only counts and groupings, not detail rows.

Permissions: log-type aggregates accept `project_ids` (visible project set), compiled into `project_id IN (...)`.
`project_ids=None` means unrestricted; an empty set is short-circuited by the caller in the service layer and not passed here
(ClickHouse's `IN ()` is a syntax error).
"""

from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import Session

from consts.heartbeat_const import HEARTBEAT_ID

# Trend window fixed at 24 hours, bucketed by hour
TREND_HOURS = 24

# How many entries each of the two lists on the page fetches
LATEST_LIMIT = 10


def _count(db: Session, sql: str, **params) -> int:
    value = db.execute(text(sql), params).scalar()
    return int(value or 0)


def _project_clause(project_ids, params: dict) -> str:
    """Visible project filter clause + bound parameters. Returns an empty string when project_ids is None (unrestricted).

    - None  -> unrestricted
    - empty set -> `AND 0` (always false). Does not generate `IN ()`: although ClickHouse happens to accept it and return always-false,
               it is not portable SQL and is easily misread as "no filter added"
    - otherwise -> `AND project_id IN (...)`, ids sorted before expansion, ensuring the same permission set
               generates identical SQL (convenient for log comparison and query caching)

    The return value starts with " AND "; the caller appends it directly after the existing WHERE.
    """
    if project_ids is None:
        return ""
    ids = sorted(project_ids)
    if not ids:
        return " AND 0"
    placeholders = []
    for offset, pid in enumerate(ids):
        key = f"vp{offset}"
        placeholders.append(f":{key}")
        params[key] = pid
    return f" AND project_id IN ({', '.join(placeholders)})"


def count_logs(db: Session, *, start: datetime, end: datetime, project_ids=None) -> int:
    """Total logs within [start, end)."""
    params = {"start": start, "end": end}
    clause = _project_clause(project_ids, params)
    return _count(
        db,
        "SELECT count() FROM log_record "
        f"WHERE timestamp >= :start AND timestamp < :end{clause}",
        **params,
    )


def count_level_logs(db: Session, *, level: str, start: datetime, end: datetime, project_ids=None) -> int:
    """Number of logs at the specified level within [start, end)."""
    params = {"start": start, "end": end, "level": level}
    clause = _project_clause(project_ids, params)
    return _count(
        db,
        "SELECT count() FROM log_record "
        f"WHERE timestamp >= :start AND timestamp < :end AND level = :level{clause}",
        **params,
    )


def count_sent_notifications(db: Session, *, start: datetime, end: datetime) -> int:
    """Number of successfully sent notifications within [start, end). The notification table stores one final-state row per send."""
    return _count(
        db,
        "SELECT count() FROM notification "
        "WHERE created_at >= :start AND created_at < :end AND status = 'sent'",
        start=start,
        end=end,
    )


def count_monitored_files(db: Session, *, project_ids=None) -> int:
    """Number of log files currently being monitored.

    log_file is ReplacingMergeTree: the same path produces multiple version rows (cursor advance, disable, etc.),
    so the enable status must be judged on the latest version per path, otherwise disabled files are still counted.
    Use argMax(enable, version) to get each path's latest state in a single aggregation.
    """
    params: dict = {}
    clause = _project_clause(project_ids, params)
    return _count(
        db,
        "SELECT sum(latest_enable) FROM ("
        "  SELECT path, argMax(enable, version) AS latest_enable"
        "  FROM log_file "
        f"  WHERE 1 = 1{clause} GROUP BY path"
        ") WHERE latest_enable = 1",
        **params,
    )


def trend_origin(db: Session, *, hours: int = TREND_HOURS) -> datetime:
    """The time of the first bucket of the trend window (inclusive).

    Deliberately uses ClickHouse's now() rather than Python's datetime.now():
    timestamp columns carry no timezone, and the bucket boundaries of `toStartOfHour` are determined by the server timezone;
    computing them separately on each side would misalign everything when the server and browser timezones differ.
    """
    hours = max(hours, 1)
    value = db.execute(
        text("SELECT toStartOfHour(now()) - INTERVAL :offset HOUR"),
        {"offset": hours - 1},
    ).scalar()
    return value


def hourly_level_counts(db: Session, *, hours: int = TREND_HOURS, project_ids=None) -> list[tuple[datetime, str, int]]:
    """Log counts grouped by [hour, level] over the last N hours, returning only buckets with data.

    Hours with no logs do not appear in the result; zero-filling is handled by the service layer.
    """
    params = {"hours": hours - 1}
    clause = _project_clause(project_ids, params)
    rows = db.execute(
        text(
            "SELECT toStartOfHour(timestamp) AS h, level, count() AS c "
            "FROM log_record "
            f"WHERE timestamp >= toStartOfHour(now()) - INTERVAL :hours HOUR{clause} "
            "GROUP BY h, level ORDER BY h"
        ),
        params,
    ).fetchall()
    return [(r[0], r[1], int(r[2])) for r in rows]


def latest_error_logs(db: Session, *, limit: int = LATEST_LIMIT, project_ids=None) -> list[tuple[str, str, str, datetime]]:
    """Latest error logs: (id, project_id, content, timestamp).

    Takes content rather than message: in practice the message column is all NULL (not filled during cleaning),
    and only content holds the original text. Flattening and truncation of content is done by the service layer.
    """
    params = {"limit": limit}
    clause = _project_clause(project_ids, params)
    rows = db.execute(
        text(
            "SELECT id, project_id, content, timestamp "
            f"FROM log_record WHERE level = 'error'{clause} "
            "ORDER BY timestamp DESC LIMIT :limit"
        ),
        params,
    ).fetchall()
    return [(r[0], r[1], r[2] or "", r[3]) for r in rows]


def project_names(db: Session, *, project_ids=None) -> dict[str, str]:
    """Project id -> name. project is ReplacingMergeTree, take the version with the largest value per id.

    When project_ids is the visible project set, narrow by `id IN (...)`, avoiding pushing the names of
    projects the user has no right to to a weaker viewer; None means unrestricted.
    """
    params: dict = {}
    where = ""
    if project_ids is not None:
        ids = sorted(project_ids)
        if not ids:
            return {}
        placeholders = []
        for offset, pid in enumerate(ids):
            key = f"pn{offset}"
            placeholders.append(f":{key}")
            params[key] = pid
        where = f" WHERE id IN ({', '.join(placeholders)})"
    rows = db.execute(
        text(
            "SELECT id, argMax(name, version) FROM project"
            f"{where} GROUP BY id"
        ),
        params,
    ).fetchall()
    return {r[0]: r[1] for r in rows}


def latest_notifications(db: Session, *, limit: int = LATEST_LIMIT, project_ids=None) -> list[dict]:
    """Recent push records (the notification table is the push ledger; each send stores one final-state row).

    project_ids is the visible project set (compiled into project_id IN (...)), avoiding leaking notifications of
    projects the user has no right to to a weaker viewer; None means unrestricted.
    """
    params = {"limit": limit}
    clause = _project_clause(project_ids, params)
    rows = db.execute(
        text(
            "SELECT id, project_id, title, level, status, error, created_at "
            f"FROM notification WHERE 1 = 1{clause} "
            "ORDER BY created_at DESC LIMIT :limit"
        ),
        params,
    ).fetchall()
    return [
        {
            "id": r[0],
            "project_id": r[1],
            "title": r[2],
            "level": r[3],
            "status": r[4],
            "error": r[5],
            "created_at": r[6],
        }
        for r in rows
    ]


def clickhouse_disks(db: Session) -> list[tuple[str, str, int, int]]:
    """Disk from ClickHouse's perspective: (name, path, total_space, free_space).

    Note this is the disk **inside the container**. Under the current deployment it is a WSL2 dynamic virtual disk (limit ~1TB),
    far larger than the host's actual available space, so it cannot be shown directly as the host's remaining space.
    """
    rows = db.execute(
        text("SELECT name, path, total_space, free_space FROM system.disks")
    ).fetchall()
    return [(r[0], r[1], int(r[2]), int(r[3])) for r in rows]


def clickhouse_database_sizes(db: Session) -> list[tuple[str, int]]:
    """Actual disk usage per database (sum of bytes_on_disk of active parts)."""
    rows = db.execute(
        text(
            "SELECT database, sum(bytes_on_disk) AS b FROM system.parts "
            "WHERE active GROUP BY database ORDER BY b DESC"
        )
    ).fetchall()
    return [(r[0], int(r[1] or 0)) for r in rows]


def latest_heartbeat_at(db: Session) -> datetime | None:
    """Get the last heartbeat time of the collection process; returns None if a heartbeat was never written.

    HAVING count() > 0 is necessary: ClickHouse's argMax returns 1970-01-01 instead of NULL on an empty set,
    and returning that directly would disguise "never had a heartbeat" as an ancient timestamp.
    This table always has only one row, but multiple versions may linger before merge, so take the max by version.
    """
    value = db.execute(
        text(
            "SELECT argMax(updated_at, version) FROM app_heartbeat "
            "WHERE id = :id HAVING count() > 0"
        ),
        {"id": HEARTBEAT_ID},
    ).scalar()
    return value


def latest_heartbeat(db: Session) -> tuple[datetime | None, str, int]:
    """Get the time, phase (init / running) and collection latency (milliseconds) of the last heartbeat.

    Fetch three columns in one query, avoiding hitting the table again every 15 seconds for the overview.
    Returns (None, "", 0) if a heartbeat was never written.
    """
    row = db.execute(
        text(
            "SELECT argMax(updated_at, version) AS t, argMax(phase, version) AS p, "
            "argMax(latency_ms, version) AS l "
            "FROM app_heartbeat WHERE id = :id HAVING count() > 0"
        ),
        {"id": HEARTBEAT_ID},
    ).fetchone()
    if row is None:
        return None, "", 0
    return row[0], (row[1] or ""), int(row[2] or 0)
