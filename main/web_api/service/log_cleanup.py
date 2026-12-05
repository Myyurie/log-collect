# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Log retention cleanup: a background thread after web_api starts, periodically deleting expired logs per system config.

Cleanup timing:
- The background thread wakes every CHECK_INTERVAL_SECONDS and only cleans when due;
- The minimum interval between actual cleanups is CLEANUP_EVERY_SECONDS (once a day)—ALTER TABLE DELETE
  is an asynchronous ClickHouse mutation with non-trivial cost, so it should not be triggered frequently;
- At startup, "last cleanup" is rewound by one day, so the first check (one hour after startup) meets the interval and cleans once immediately.
- When retention days is 0 no cleanup is done (default).
"""

import threading
import time

from core.database import SessionLocal
from utils.logger import get_logger
from web_api.crud.log_record_crud import delete_older_than
from web_api.service import system_config_service

logger = get_logger("log_cleanup", filename="web_api.log")

CHECK_INTERVAL_SECONDS = 3600       # wake every hour to check whether it is due
CLEANUP_EVERY_SECONDS = 24 * 3600   # minimum interval between actual cleanups (once a day)

_last_cleanup = 0.0
_lock = threading.Lock()


def _run_once() -> None:
    """If retention days is configured and it is due, run one cleanup."""
    global _last_cleanup
    if time.monotonic() - _last_cleanup < CLEANUP_EVERY_SECONDS:
        return
    db = SessionLocal()
    try:
        days = system_config_service.get_retention_days(db)
        if days <= 0:
            return
        with _lock:
            if time.monotonic() - _last_cleanup < CLEANUP_EVERY_SECONDS:
                return
            delete_older_than(db, days)
            _last_cleanup = time.monotonic()
            logger.info("log cleanup executed: retention=%d days", days)
    finally:
        db.close()


def _loop(stop: threading.Event) -> None:
    while not stop.wait(CHECK_INTERVAL_SECONDS):
        try:
            _run_once()
        except Exception as exc:  # noqa: BLE001 a single round's failure does not affect subsequent ones
            logger.exception("log cleanup failed: %s", exc)


def start_cleanup_thread() -> threading.Event:
    """Start the background cleanup thread; returns the stop event for setting at lifecycle end."""
    global _last_cleanup
    _last_cleanup = time.monotonic() - CLEANUP_EVERY_SECONDS
    stop = threading.Event()
    threading.Thread(target=_loop, args=(stop,), name="log-cleanup", daemon=True).start()
    logger.info(
        "log cleanup thread started (check=%ss, cleanup=%ss)",
        CHECK_INTERVAL_SECONDS,
        CLEANUP_EVERY_SECONDS,
    )
    return stop
