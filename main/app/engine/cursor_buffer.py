# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""log_file cursor write buffer: accumulates high-frequency single-row INSERTs into one batch write.

Background
----------
log_file is a ReplacingMergeTree; each cursor advance is an INSERT of a new version row.
When logs are active (5000+ files, every write triggers an event), this table gets a lone INSERT
dozens of times per second, each producing a part. A runaway part count hits two problems:

1. ClickHouse's background merge cannot keep up; a single table having thousands of parts slows queries;
2. When IO is unstable (e.g. Docker Desktop + Windows volumes) it easily writes 0-byte
   half-baked parts, and once max_suspicious_broken_parts is reached the whole table refuses to mount
   (TOO_MANY_UNEXPECTED_DATA_PARTS drags down the loading of the entire database).

Approach
--------
Cursor updates are first written to an in-memory buffer, then bulk_inserted once when any condition is met:
- buffer count >= FLUSH_ROWS
- more than FLUSH_INTERVAL seconds since the last flush

This module only handles buffering and flushing; the caller (handler / worker) is responsible for calling
flush_all() before shutdown so the last batch of cursors is not lost.

Concurrency: the buffer is locked per thread. The consumer thread writes, the heartbeat/main thread flushes,
neither blocking the other for long (flush holds the lock, but INSERT is millisecond-level).
"""

import threading
import time
from datetime import datetime

from sqlalchemy.orm import Session

from core.database import get_db
from models.log_file import LogFile
from utils.logger import get_logger

logger = get_logger("log_file_buffer")

# How many cursor updates to accumulate before flushing
FLUSH_ROWS = 200
# Max time (seconds) to force a flush: ensures cursors do not sit in memory indefinitely under low write frequency
FLUSH_INTERVAL = 2.0
# Max rows per single INSERT statement, to avoid exceeding ClickHouse's max_query_size
_INSERT_BATCH = 5000


class _Pending:
    """A pending cursor update (holds all fields needed to write the new version row)."""

    __slots__ = (
        "id", "project_id", "path", "filename", "filename_pattern",
        "enable", "last_position", "created_at", "version",
    )

    def __init__(self, **kwargs) -> None:
        for key in self.__slots__:
            setattr(self, key, kwargs[key])


class CursorBuffer:
    def __init__(
        self,
        *,
        max_rows: int = FLUSH_ROWS,
        interval: float = FLUSH_INTERVAL,
    ) -> None:
        self._lock = threading.Lock()
        self._pending: dict[str, _Pending] = {}  # id -> latest entry
        self._last_flush = time.monotonic()
        self._max_rows = max_rows
        self._interval = interval
        # Stats: to observe batch effects in logs
        self._writes = 0
        self._flushes = 0
        self._next_retry = 0.0
        self._fail_streak = 0

    # ---------- Write ----------
    def push(
        self,
        *,
        id: str,
        project_id: str,
        path: str,
        filename: str,
        filename_pattern: str | None,
        enable: int,
        last_position: int,
        created_at: datetime | None,
        version: int,
    ) -> None:
        """Record a cursor update. Multiple updates to the same file keep only the last one."""
        item = _Pending(
            id=id,
            project_id=project_id,
            path=path,
            filename=filename,
            filename_pattern=filename_pattern,
            enable=enable,
            last_position=last_position,
            created_at=created_at,
            version=version,
        )
        with self._lock:
            previous = self._pending.get(id)
            # A new event for the same file arrives during the buffer window: version must not go backwards,
            # otherwise ReplacingMergeTree arbitrarily keeps one row when versions are equal
            if previous is not None and previous.version > item.version:
                item.version = previous.version
            self._pending[id] = item
            self._writes += 1
            should_flush = len(self._pending) >= self._max_rows
        if should_flush:
            self.flush()

    # ---------- Flush ----------
    def maybe_flush(self) -> None:
        """Call periodically: flush if there is data and the interval since the last flush has elapsed."""
        with self._lock:
            if not self._pending:
                return
            if time.monotonic() - self._last_flush < self._interval:
                return
        self.flush()

    def flush(self) -> int:
        """Write the buffer out in one go, returning the number of rows written this time. On failure, only log; data stays in the buffer."""
        with self._lock:
            if not self._pending:
                self._last_flush = time.monotonic()
                return 0
            # Backoff period after a failed flush: the DB is usually unavailable, retrying would just spam the logs
            if time.monotonic() < self._next_retry:
                return 0
            batch = list(self._pending.values())
            self._pending.clear()

        now = datetime.now()
        rows = [
            {
                "id": item.id,
                "project_id": item.project_id,
                "path": item.path,
                "filename": item.filename,
                "filename_pattern": item.filename_pattern,
                "enable": item.enable,
                "last_position": item.last_position,
                "created_at": item.created_at,
                "updated_at": now,
                "version": item.version,
            }
            for item in batch
        ]

        try:
            with get_db() as db:
                _bulk_insert(db, rows)
        except Exception as exc:  # noqa: BLE001 write failure must not swallow data
            with self._lock:
                self._fail_streak += 1
                streak = self._fail_streak
                # Exponential backoff, capped at 60 seconds
                backoff = min(60.0, 2.0 ** min(streak, 5))
                self._next_retry = time.monotonic() + backoff
            # Take only the first line: the clickhouse driver's exception message contains a full stack trace that would spam the logs
            first_line = str(exc).splitlines()[0] if str(exc) else type(exc).__name__
            logger.warning(
                "cursor flush failed (%d rows kept, retry in %.0fs): %s",
                len(rows), backoff, first_line,
            )
            with self._lock:
                # Put back into the buffer: if the same id has a newer update during this time, the new one takes priority
                for item in batch:
                    self._pending.setdefault(item.id, item)
            return 0

        with self._lock:
            self._last_flush = time.monotonic()
            self._flushes += 1
            self._fail_streak = 0
            self._next_retry = 0.0
        logger.debug("cursor flush: %d row(s)", len(rows))
        return len(rows)

    def position_of(self, file_id: str) -> int | None:
        """Read-through: returns the new cursor if the buffer already has an update for the file, otherwise None.

        The caller must use this value instead of the old row in the DB, otherwise the next event for the same file
        re-reads from the old cursor, causing duplicate ingestion.
        """
        with self._lock:
            item = self._pending.get(file_id)
            return None if item is None else item.last_position

    def discard(self, file_id: str) -> int | None:
        """Discard the file's pending row, returning its original version (None if absent).

        Used for scenarios that must write to the DB immediately, such as "file deleted/disabled": first drop the
        older cursor row in the buffer so the later flush does not overwrite the disable row with the same version.
        """
        with self._lock:
            item = self._pending.pop(file_id, None)
            return None if item is None else item.version

    def pending(self) -> int:
        with self._lock:
            return len(self._pending)

    def stats(self) -> dict:
        with self._lock:
            return {
                "writes": self._writes,
                "flushes": self._flushes,
                "pending": len(self._pending),
            }


def _bulk_insert(db: Session, rows: list[dict]) -> None:
    """Bulk insert in batches; one commit per batch."""
    for start in range(0, len(rows), _INSERT_BATCH):
        chunk = rows[start : start + _INSERT_BATCH]
        db.bulk_insert_mappings(LogFile, chunk)
        db.commit()


# Process-level singleton: all cursor updates on the collection side share one buffer
buffer = CursorBuffer()
