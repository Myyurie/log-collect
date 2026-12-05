# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Container log collector: reads container logs in real time via the docker-api follow stream and persists them.

Differences from file collection:
- Timestamps come directly from docker's `timestamps=true` prefix (nanosecond), not from the rule's date-format parsing
- Framing is done by docker, one line each, not via the rule's split_pattern
- No rule_engine association; only log classification (log_classification) determines the level
- The cursor is a nanosecond Unix timestamp (project_container.last_ns), not a byte offset

Stream protocol (handled by docker-api):
Each line looks like `@@<stream type>@@<timestamps> <body>\\n`, stream type 1=stdout 2=stderr 0=stdin.
"""

import re
import threading
import time
from datetime import datetime, timezone

import httpx
from sqlalchemy.orm import Session

from consts.level_const import DEFAULT_LEVEL, LEVEL_VALUES
from core.config import settings
from core.database import get_db
from app.crud import log_classification_crud, log_file_crud, log_record_crud, project_container_crud
from app.engine.processor import classifier
from utils.logger import get_logger

logger = get_logger("container_tailer")

_STREAM_PREFIX = re.compile(r"^@@([012])@@")
# docker timestamps prefix: 2026-10-21T15:04:05.123456789Z
_TS_PREFIX = re.compile(r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d{1,9}))?Z ?")

_STREAM_NAMES = {0: "stdin", 1: "stdout", 2: "stderr"}


def parse_line(raw: str) -> tuple[int, int, str] | None:
    """Parse one line of stream data, returning (stream type, nanosecond timestamp, body).

    Lines that cannot be recognized (missing prefix) return None; the caller skips them and logs.
    """
    match = _STREAM_PREFIX.match(raw)
    if not match:
        return None
    stream_type = int(match.group(1))
    rest = raw[match.end() :]

    ts_match = _TS_PREFIX.match(rest)
    if not ts_match:
        return None
    seconds = int(
        datetime.strptime(ts_match.group(1), "%Y-%m-%dT%H:%M:%S")
        .replace(tzinfo=timezone.utc)
        .timestamp()
    )
    fraction = (ts_match.group(2) or "").ljust(9, "0")
    last_ns = seconds * 1_000_000_000 + int(fraction)
    return stream_type, last_ns, rest[ts_match.end() :]


def ns_to_since(last_ns: int) -> str:
    """Nanosecond cursor -> docker `since` parameter (Unix seconds + 9 decimals, closed interval).

    Uses "last entry + 1ns" as the start, so only 0 duplicates occur.
    """
    value = last_ns + 1
    return f"{value // 1_000_000_000}.{value % 1_000_000_000:09d}"


def ns_to_datetime(last_ns: int) -> datetime:
    """Nanosecond timestamp -> local-timezone datetime (for persistence)."""
    return datetime.fromtimestamp(last_ns / 1_000_000_000).replace(tzinfo=None)


class ContainerTailer:
    """Spawns a thread per container registered in project_container to follow logs."""

    def __init__(self) -> None:
        self._running = False
        self._threads: list[threading.Thread] = []
        self._stop_event = threading.Event()
        self._retired: set[str] = set()

    def start(self) -> None:
        if not settings.docker_api_url:
            logger.warning("docker_api_url not configured, container collection disabled")
            return
        self._running = True
        self._stop_event.clear()
        # Log classification and project registration: each container thread holds its own session, no interference
        with get_db() as db:
            entries = project_container_crud.list_enabled(db)
        for entry in entries:
            thread = threading.Thread(
                target=self._tail_loop,
                args=(entry.project_id, entry.container_name),
                name=f"container-{entry.container_name}",
                daemon=True,
            )
            thread.start()
            self._threads.append(thread)
        logger.info("container tailer started, %d container(s)", len(entries))

    def stop(self) -> None:
        self._running = False
        self._stop_event.set()
        for thread in self._threads:
            thread.join(timeout=3)
        self._threads.clear()
        logger.info("container tailer stopped")

    # ---------- Single-container loop ----------
    def _tail_loop(self, project_id: str, container_name: str) -> None:
        failures = 0
        while self._running and not self._stop_event.is_set():
            if project_id in self._retired:
                return
            try:
                self._follow_once(project_id, container_name)
                failures = 0
            except httpx.RemoteProtocolError as exc:
                # Upstream actively ends the stream (follow duration cap / idle timeout), which manifests as the connection being closed early.
                # This is normal rotation, not a fault: no stack trace, no backoff, just reconnect and keep reading.
                logger.debug("container %s stream rotated: %s", container_name, exc)
                failures = 0
            except Exception as exc:  # noqa: BLE001 a single container's exception must not drag down other containers
                failures += 1
                logger.exception("container %s tail failed: %s", container_name, exc)
                # Exponential backoff, capped at 30 seconds; reset to zero after one successful round
                self._stop_event.wait(min(30, 2 ** min(failures, 5)))

    def _retire(self, project_id: str) -> None:
        self._retired.add(project_id)

    def _follow_once(self, project_id: str, container_name: str) -> None:
        with get_db() as db:
            entry = project_container_crud.get_by_project(db, project_id)
            if entry is None or not entry.enabled:
                # Project deleted or switched back to file type: the thread retires to avoid spinning on reconnects
                logger.info("container %s registration gone, tailer exits", container_name)
                self._retire(project_id)
                return
            last_ns = entry.last_ns or 0
            init_tail = entry.init_tail or 0
            # Virtual file registration: log_record.file_id needs it. One per container, created only on first creation,
            # subsequent batches reuse the same id without querying the DB each batch.
            file_obj = log_file_crud.register(
                db,
                project_id=project_id,
                path=f"docker://{container_name}",
                filename=f"{container_name}.log",
            )
            file_id = file_obj.id

        params: dict[str, str] = {"follow": "true", "timestamps": "true"}
        if last_ns > 0:
            params["since"] = ns_to_since(last_ns)
        # First collection: backfill only init_tail entries; 0 means start from the current end
        params["tail"] = str(init_tail) if init_tail > 0 else "0"

        url = f"{settings.docker_api_url.rstrip('/')}/api/v1/containers/{container_name}/logs"
        headers = {"Authorization": f"Bearer {settings.resolved_docker_api_token}"}
        # read timeout is slightly longer than the follow cap: normally docker-api ends the stream itself at the deadline,
        # this timeout only covers the extreme case of a "stuck proxy".
        timeout = httpx.Timeout(
            connect=10.0,
            read=settings.container_follow_seconds + 30,
            write=30.0,
            pool=10.0,
        )

        buffer: list[tuple[int, int, str]] = []
        last_seen_ns = last_ns
        last_flush = time.monotonic()
        # When the connection drops, the buffer may still hold unpersisted lines: must flush in the outer finally,
        # otherwise these logs are replayed via `since` after reconnecting (duplicate ingestion) or lost.
        interrupted = False
        try:
            with httpx.Client(timeout=timeout) as client:
                with client.stream("GET", url, params=params, headers=headers) as resp:
                    if resp.status_code != 200:
                        logger.warning(
                            "container %s logs returned %s: %s",
                            container_name,
                            resp.status_code,
                            resp.read()[:200],
                        )
                        self._stop_event.wait(5)
                        return

                    for line in resp.iter_lines():
                        if not self._running or self._stop_event.is_set():
                            return
                        if not line:
                            continue
                        parsed = parse_line(line)
                        if parsed is None:
                            logger.debug("unparsed container line: %r", line[:120])
                            continue
                        buffer.append(parsed)
                        # Once a batch accumulates, or the time since the last persist exceeds flush_interval, persist:
                        # the follow stream may go long without new logs; relying only on batch size would leave a few logs stuck in memory
                        if (
                            len(buffer) >= settings.container_batch_size
                            or time.monotonic() - last_flush >= settings.container_flush_interval
                        ):
                            last_seen_ns = self._flush(
                                project_id, container_name, file_id, buffer, last_seen_ns
                            )
                            buffer = []
                            last_flush = time.monotonic()
        except httpx.HTTPError:
            interrupted = True
            raise
        finally:
            # Whether it ends normally or disconnects, lines already read must be persisted and the cursor advanced
            if buffer:
                try:
                    self._flush(project_id, container_name, file_id, buffer, last_seen_ns)
                except Exception as exc:  # noqa: BLE001 persist failure is handled by the outer retry logic
                    logger.warning(
                        "container %s flush on disconnect failed: %s", container_name, exc
                    )
            if interrupted:
                logger.debug("container %s stream interrupted, will reconnect", container_name)

    # ---------- Persistence ----------
    def _flush(
        self,
        project_id: str,
        container_name: str,
        file_id: str,
        batch: list[tuple[int, int, str]],
        previous_ns: int,
    ) -> int:
        """Persist a batch of parse results, advancing the cursor on success. On failure, return the original cursor (re-read next time)."""
        with get_db() as db:
            entry = project_container_crud.get_by_project(db, project_id)
            if entry is None:
                return previous_ns
            classifications = log_classification_crud.list_enabled(db, project_id)

            records: list[dict] = []
            max_ns = previous_ns
            for stream_type, last_ns, content in batch:
                level = _pick_level(
                    classifications,
                    content,
                    stream_type,
                    entry.stdout_level,
                    entry.stderr_level,
                )
                ts = ns_to_datetime(last_ns)
                records.append(
                    {
                        "project_id": project_id,
                        "file_id": file_id,
                        "rule_id": None,
                        "classification_id": None,
                        "timestamp": ts,
                        "collected_at": datetime.now(),
                        "level": level,
                        "level_value": LEVEL_VALUES.get(level, LEVEL_VALUES[DEFAULT_LEVEL]),
                        "content": content,
                        "message": None,
                        "filename": f"{container_name}.log",
                        "extra": None,
                    }
                )
                if last_ns > max_ns:
                    max_ns = last_ns

            # Persist first, then advance the cursor: reversing the order loses data
            log_record_crud.create_many(db, records)
            project_container_crud.update_cursor(db, entry, last_ns=max_ns)
            logger.info(
                "container %s ingested %d record(s) up to %s",
                container_name,
                len(records),
                ns_to_datetime(max_ns),
            )
            return max_ns


def _pick_level(
    classifications: list,
    content: str,
    stream_type: int,
    stdout_level: str | None,
    stderr_level: str | None,
) -> str:
    """Use the classification level if a classification rule matches; otherwise use the default level for that stream type."""
    classification, level, _ = classifier.match(classifications, content)
    if classification is not None:
        return level
    default = stderr_level if stream_type == 2 else stdout_level
    return default or DEFAULT_LEVEL
