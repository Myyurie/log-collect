# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Home overview business: aggregate data from various sources + short-TTL cache.

The home page polls every 20 seconds, and queries like system.parts scan all parts of the system DB,
and host disk and CPU also require system calls; opening a few more pages would repeatedly saturate ClickHouse.
Therefore the entire response is cached in-process for TTL seconds; during the cache period all requests share the same result.

Permissions: log-type metrics (total/by-level/trend/latest errors) are narrowed by the current administrator's **visible projects**,
so the cache must be separated per user dimension—the cache key takes the fingerprint of the "visible project id set",
not the admin id (multiple administrators with the same visible set can share the same cache).
Platform-level metrics such as project count, disk, CPU do not vary with permission, but caching them together is harmless.
"""

import hashlib
import shutil
import threading
import time
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from consts.heartbeat_const import HEARTBEAT_TIMEOUT
from consts.level_const import LEVEL_VALUES
from core.config import BASE_DIR
from models.admin import Admin
from web_api.crud import overview_crud
from web_api.service import admin_service

# Cache validity (seconds). The frontend polls every 20s; the cache takes a slightly shorter value:
# at least one of two consecutive polls will actually refresh, while converging concurrent requests into a single query.
CACHE_TTL_SECONDS = 15

# ClickHouse disk usage is cached separately: system.parts scans all active parts,
# the most expensive query on the whole page, while disk capacity itself changes very slowly.
CH_SIZE_TTL_SECONDS = 30

# Trend chart fixed at 24 hourly buckets
TREND_HOURS = overview_crud.TREND_HOURS

# Content length displayed per entry in the latest error list
ERROR_PREVIEW_LEN = 80

# Fixed order of levels in the trend chart; the frontend stacks and colors in this order
TREND_LEVELS = tuple(LEVEL_VALUES.keys())

_cache_lock = threading.Lock()
# key = visible project set fingerprint; value = {"at": monotonic clock, "data": response body}
_cache: dict[str, dict] = {}

# Independent cache for ClickHouse disk usage (key is always a single value, unrelated to permission)
_ch_size_lock = threading.Lock()
_ch_size_cache: dict = {"at": 0.0, "sizes": None}


def _scope_key(admin: Admin, visible: set[str]) -> str:
    """A global super uses a fixed key (the visible set is always all projects); the rest take a fingerprint of the visible project set.

    Use the visible set rather than admin.id as the key: global supers, and administrators with the same visible set,
    can share the cache, avoiding storing a copy per administrator.
    """
    if admin_service.is_unrestricted(admin):
        return "__all__"
    digest = hashlib.sha1(",".join(sorted(visible)).encode("utf-8")).hexdigest()
    return digest


def _prime_cpu() -> None:
    """Prime the CPU sample.

    psutil.cpu_percent(interval=None) returns the usage "since the last call";
    the first call has no baseline and always returns 0.0. Call it once at module import to establish a baseline,
    so that subsequent reads give the real value.
    """
    try:
        import psutil

        psutil.cpu_percent(interval=None)
    except Exception:  # noqa: BLE001 if it cannot be obtained, so be it; the page shows 0
        pass


_prime_cpu()


def _build(db: Session, visible: set[str]) -> dict:
    """Assemble cacheable fields. Operational status (health) is not included; see get_overview."""
    return {
        "collected_at": datetime.now(),
        "kpi": _build_kpi(db, visible),
        "trend": _build_trend(db, visible),
        "latest_errors": _build_latest_errors(db, visible),
        "latest_notifications": overview_crud.latest_notifications(
            db, project_ids=visible
        ),
    }


def get_overview(db: Session, admin: Admin) -> dict:
    """Fetch all home page data.

    Statistic-type fields (kpi / trend / the two lists) go through the TTL cache;
    operational status (health: disk, ClickHouse usage, collection status, CPU, memory) is computed in real time each time,
    because it reflects "whether things are normal right now"; a 15-second lag would delay the detection of problems
    such as collection dropping offline or the disk filling up.

    The cache is sharded by visible project set (see _scope_key): administrators with different permissions do not share the same result,
    otherwise a viewer would read the full statistics in the super's cache.
    """
    visible = admin_service.visible_project_ids(db, admin)
    key = _scope_key(admin, visible)

    now = time.monotonic()
    cached = _cache.get(key)
    if cached is not None and now - cached["at"] < CACHE_TTL_SECONDS:
        data = dict(cached["data"])
    else:
        # Rebuild while holding the lock, avoiding concurrent requests all penetrating to ClickHouse at the moment the cache expires
        with _cache_lock:
            now = time.monotonic()
            cached = _cache.get(key)
            if cached is not None and now - cached["at"] < CACHE_TTL_SECONDS:
                data = dict(cached["data"])
            else:
                data = _build(db, visible)
                _cache[key] = {"data": data, "at": time.monotonic()}
                data = dict(data)

    data["health"] = _build_health(db)
    return data


def _build_latest_errors(db: Session, visible: set[str]) -> list[dict]:
    """Latest error list: join project name + flatten content into a single-line preview.

    The raw log content contains newlines (a single log is often a multi-line stack trace); stuffing it directly into a single-line list
    would break the layout; flattening whitespace before truncating is more deterministic than CSS truncation on the frontend, and saves transfer size.
    """
    names = overview_crud.project_names(db, project_ids=visible)
    rows = overview_crud.latest_error_logs(db, project_ids=visible)
    return [
        {
            "id": log_id,
            "project_id": pid,
            # The project may have been deleted or unregistered; fall back to showing the raw id rather than blank
            "project_name": names.get(pid) or pid,
            "preview": _flatten(content),
            "timestamp": ts,
        }
        for log_id, pid, content, ts in rows
    ]


def _flatten(content: str) -> str:
    """Flatten multi-line logs into a single line and truncate."""
    text = " ".join(content.split())
    if len(text) > ERROR_PREVIEW_LEN:
        return text[:ERROR_PREVIEW_LEN] + "…"
    return text or "—"


def _build_kpi(db: Session, visible: set[str]) -> dict:
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    tomorrow_start = today_start + timedelta(days=1)

    return {
        "today_total": overview_crud.count_logs(
            db, start=today_start, end=tomorrow_start, project_ids=visible
        ),
        "today_error": overview_crud.count_level_logs(
            db, level="error", start=today_start, end=tomorrow_start, project_ids=visible
        ),
        "today_warn": overview_crud.count_level_logs(
            db, level="warn", start=today_start, end=tomorrow_start, project_ids=visible
        ),
        "today_sent_notification": overview_crud.count_sent_notifications(
            db, start=today_start, end=tomorrow_start
        ),
        # Project count is based on visible projects, consistent with the list page
        "project_count": len(visible),
        # Number of currently monitored log files. Narrowed by visible projects; visible contains only enabled projects,
        # so files of deleted projects are naturally not counted.
        "monitored_files": overview_crud.count_monitored_files(
            db, project_ids=visible
        ),
    }


def _ch_sizes(db: Session) -> list[tuple[str, int]]:
    """ClickHouse per-database disk usage, with a 30-second cache.

    system.parts scans all active parts, the most expensive query on the whole page;
    disk capacity itself changes very slowly, so there is no need to recompute on every request.
    """
    now = time.monotonic()
    if _ch_size_cache["sizes"] is not None and now - _ch_size_cache["at"] < CH_SIZE_TTL_SECONDS:
        return _ch_size_cache["sizes"]
    with _ch_size_lock:
        now = time.monotonic()
        if _ch_size_cache["sizes"] is not None and now - _ch_size_cache["at"] < CH_SIZE_TTL_SECONDS:
            return _ch_size_cache["sizes"]
        sizes = overview_crud.clickhouse_database_sizes(db)
        _ch_size_cache.update({"sizes": sizes, "at": time.monotonic()})
        return sizes


def _build_health(db: Session) -> dict:
    host = _host_disk()
    sizes = _ch_sizes(db)
    last_seen, phase, latency_ms = overview_crud.latest_heartbeat(db)
    latency_seconds = latency_ms / 1000.0

    health = {
        "host_disk_path": host["path"],
        "host_disk_total": host["total"],
        "host_disk_free": host["free"],
        "host_disk_used_percent": host["used_percent"],
        # Return only the total: the system DB (CH self-monitoring logs) usually accounts for the vast majority;
        # breaking it down would instead make people think business logs ate that much disk
        "ch_total_bytes": sum(b for _, b in sizes),
        # Three states: running / init / stopped.
        # init means the process is alive but still doing the initial scan (the collector has not started yet, logs will not be ingested for now).
        "collector_status": _collector_status(last_seen, phase),
        # Compatible with the old frontend field: both init and running count as "alive"
        "collector_running": _is_alive(last_seen),
        # Collection latency (seconds): max wait from a new log landing on disk to being discovered. The tiers are decided by the frontend
        "collector_latency_seconds": round(latency_seconds, 2),
    }
    health.update(_cpu_and_memory())
    return health


def _is_alive(last_seen: datetime | None) -> bool:
    """Whether the heartbeat falls within the timeout window.

    app and web_api are two independent processes; web_api cannot directly probe liveness.
    Do not instead read the modification time of logs/app.log—web_api writes to that file too, which would cause false positives.
    """
    if last_seen is None:
        return False
    return (datetime.now() - last_seen).total_seconds() <= HEARTBEAT_TIMEOUT


def _collector_status(last_seen: datetime | None, phase: str) -> str:
    """Collection status three states: running / init / stopped.

    An empty phase is an old-version heartbeat row (data from before that column went live); treat it as running,
    avoiding reporting a normally running collector as stopped the moment after upgrade.
    """
    if not _is_alive(last_seen):
        return "stopped"
    return "init" if phase == "init" else "running"


def _cpu_and_memory() -> dict:
    """CPU / memory of the machine running web_api.

    psutil.cpu_percent called without arguments returns the average "since the last call" and does not block;
    combined with priming at module import, each read gives the real usage between two samples.
    Without psutil everything falls back to 0; the page shows no data rather than an error.
    """
    try:
        import psutil
    except ImportError:
        return {
            "cpu_percent": 0.0,
            "cpu_cores": 0,
            "memory_used_percent": 0.0,
            "memory_total": 0,
            "memory_used": 0,
        }

    memory = psutil.virtual_memory()
    return {
        "cpu_percent": round(psutil.cpu_percent(interval=None), 1),
        "cpu_cores": psutil.cpu_count() or 0,
        "memory_used_percent": round(memory.percent, 1),
        "memory_total": int(memory.total),
        "memory_used": int(memory.used),
    }


def _host_disk() -> dict:
    """The **real** capacity of the disk where the project resides.

    This is the only disk number that can reflect real risk: ClickHouse runs in Docker/WSL2,
    its internal system.disks reports the virtual disk limit (about 1TB on this machine),
    while the virtual disk actually lives on the host disk where BASE_DIR is (E: on this machine, with less free space).
    """
    try:
        usage = shutil.disk_usage(BASE_DIR)
        total, free = usage.total, usage.free
        used_percent = round((total - free) / total * 100, 1) if total else 0.0
    except OSError:
        return {"path": str(BASE_DIR), "total": 0, "free": 0, "used_percent": 0.0}

    anchor = BASE_DIR.anchor or str(BASE_DIR)
    return {
        "path": anchor,
        "total": total,
        "free": free,
        "used_percent": used_percent,
    }


def _build_trend(db: Session, visible: set[str]) -> list[dict]:
    """Log counts by hour x level over the last 24 hours; missing hours are zero-filled.

    The starting point is computed with ClickHouse's now() (see trend_origin), avoiding the whole curve misaligning
    when the server and browser timezones differ.
    """
    origin = overview_crud.trend_origin(db, hours=TREND_HOURS)
    buckets = [origin + timedelta(hours=i) for i in range(TREND_HOURS)]

    counts: dict[datetime, dict[str, int]] = {}
    for hour, level, count in overview_crud.hourly_level_counts(
        db, hours=TREND_HOURS, project_ids=visible
    ):
        counts.setdefault(hour, {})[level] = count

    trend = []
    for bucket in buckets:
        per_level = counts.get(bucket, {})
        levels = {lv: int(per_level.get(lv, 0)) for lv in TREND_LEVELS}
        # Also carry unregistered levels (dirty data) along, avoiding the frontend silently dropping data
        for lv, c in per_level.items():
            levels.setdefault(lv, int(c))
        trend.append({"time": bucket, "levels": levels})
    return trend
