# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Scheduling hub: 7*24 resident main loop, task pacing, exception retry, graceful start/stop.

Orchestrates collector -> queue -> processor -> crud; does not implement specific business logic.
"""

import os
import signal
import threading
import time
from queue import Queue

from consts.heartbeat_const import (
    HEARTBEAT_INTERVAL,
    PHASE_INIT,
    PHASE_RUNNING,
)
from core.config import settings
from core.database import get_db
from app.crud import (
    app_heartbeat_crud,
    log_file_crud,
    project_crud,
    rule_engine_crud,
)
from app.engine import cursor_buffer
from app.engine.collector.file_collector import FileCollector
from app.engine.collector.container_tailer import ContainerTailer
from app.engine.alert.notifier import Notifier
from app.engine.processor import handler
from app.schemas.collect_schema import FileEvent
from utils.logger import get_logger

logger = get_logger("worker")

# Queue exit sentinel
_SENTINEL = object()


def project_dir(project_id: str) -> str:
    """The project's mount directory inside the container: <collect_root>/<project_id>/.

    On the host, the corresponding project's log directory is mounted here externally (docker run -v).
    """
    return os.path.join(settings.collect_root, project_id)


class Worker:
    """Global main-loop scheduler."""

    def __init__(self) -> None:
        self._running = False
        self.queue: Queue = Queue()
        self.collector = FileCollector(self.queue)
        self.container_tailer = ContainerTailer()
        self.notifier = Notifier()
        self._consumer_thread: threading.Thread | None = None
        self._heartbeat_thread: threading.Thread | None = None
        # Current collection phase, read in real time by the heartbeat thread; init during the initial scan
        self._phase: str = PHASE_RUNNING

    # ---------- Heartbeat ----------
    def _heartbeat_loop(self) -> None:
        """Periodically write a heartbeat for the management platform to judge collection-process liveness.

        phase is determined by self._phase: writes init during the initial scan, switches to running after the scan.
        DB write failure only logs and does not interrupt: heartbeat availability should not outrank collection itself;
        if it truly dies, the web_api side times out and judges it as stopped.
        """
        while self._running:
            try:
                latency_ms = int(self.collector.latency_seconds() * 1000)
                with get_db() as db:
                    app_heartbeat_crud.beat(
                        db, phase=self._phase, latency_ms=latency_ms
                    )
            except Exception as exc:  # noqa: BLE001
                logger.warning("heartbeat write failed: %s", exc)
            time.sleep(HEARTBEAT_INTERVAL)

    # ---------- Queue consumption ----------
    def _consume_loop(self) -> None:
        """Consume the queue: hand file events to the processor."""
        logger.info("consumer thread started")
        while True:
            item = self.queue.get()
            if item is _SENTINEL:
                break
            try:
                handler.handle_event(item)
            except Exception as exc:  # noqa: BLE001 a single failure does not affect subsequent items
                logger.exception("process event error: %s", exc)
        logger.info("consumer thread stopped")

    # ---------- Start ----------
    def start(self) -> None:
        """Start the resident process: consumer thread + collectors + keep-alive main loop."""
        self._running = True
        signal.signal(signal.SIGINT, self._handle_stop)
        signal.signal(signal.SIGTERM, self._handle_stop)

        self._consumer_thread = threading.Thread(
            target=self._consume_loop, daemon=True
        )
        self._consumer_thread.start()

        # The heartbeat thread must start before the initial scan with phase=init:
        # otherwise there is no heartbeat during the scan and web_api misjudges "scanning" as "stopped".
        self._phase = PHASE_INIT
        self._heartbeat_thread = threading.Thread(
            target=self._heartbeat_loop, daemon=True, name="heartbeat"
        )
        self._heartbeat_thread.start()

        with get_db() as db:
            projects = project_crud.list_enabled(db)
        # File-type projects monitor <collect_root>/<project_id>/; container-type goes through docker-api without a mounted directory
        file_projects = [p for p in projects if (p.source_type or "file") == "file"]
        roots = [project_dir(p.id) for p in file_projects]
        self._initial_scan(file_projects)
        self.collector.start(roots)
        self.container_tailer.start()
        self.notifier.start()
        # Scan complete, collectors started; switch to the normal collection phase
        self._phase = PHASE_RUNNING

        logger.info("worker started")
        while self._running:
            # Even at low write frequency, periodically persist the cursor buffer
            try:
                cursor_buffer.buffer.maybe_flush()
            except Exception as exc:  # noqa: BLE001 a flush failure must not interrupt the main loop
                logger.warning("cursor buffer flush failed: %s", exc)
            time.sleep(1)

        self._shutdown()

    def _initial_scan(self, projects: list) -> None:
        """Initial scan: register log files under each project's mount directory that **match a rule**.

        Performance notes (measured with 780k files):
        - One list_by_project retrieves registered files for in-memory comparison, avoiding per-file point queries;
        - Filenames are first coarse-filtered by the rule's filename_pattern; files matching no rule are not registered
          (over 95% of directories like Program Files are .dll/.exe, skipped outright during the scan);
        - New files are batch-inserted (one RTT per batch), no longer committed per file.

        init_load=0: the cursor jumps directly to the current file size (no historical logs collected).
        init_load=1: unregistered files are read in full from 0; files with an existing cursor are read incrementally from it.
        """
        with get_db() as db:
            for project in projects:
                root = project_dir(project.id)
                if not os.path.isdir(root):
                    logger.warning(
                        "mount dir missing for project %s: %s "
                        "(check the docker run -v mapping)",
                        project.id, root,
                    )
                    continue

                rules = rule_engine_crud.list_enabled(db, project.id)
                compiled = rule_engine_crud.compile_patterns(rules)
                if not compiled:
                    logger.warning(
                        "project %s has no enabled rule with filename_pattern, skip scan",
                        project.id,
                    )
                    continue

                known = log_file_crud.list_by_project(db, project.id)
                init_load = bool(project.init_load)

                new_files: list[tuple[str, str, int]] = []
                # path -> (new cursor, whether to re-enable)
                changes: dict[str, tuple[int, bool]] = {}

                for dirpath, _dirnames, filenames in os.walk(root):
                    for name in filenames:
                        if not rule_engine_crud.matches_any(compiled, name):
                            continue
                        path = os.path.normpath(os.path.join(dirpath, name))
                        try:
                            size = os.path.getsize(path)
                        except OSError:
                            continue

                        obj = known.get(path)
                        if obj is None:
                            new_files.append(
                                (path, name, 0 if init_load else size)
                            )
                            continue
                        if not obj.enable:
                            # Re-enable: cursor determined by init_load (0=full read, size=from the end)
                            changes[path] = (0 if init_load else size, True)
                        elif init_load and (obj.last_position or 0) != size:
                            # Existing cursor and historical readback requested: the cursor itself is unchanged, only trigger one processing pass
                            changes[path] = (obj.last_position or 0, False)

                inserted = log_file_crud.register_many(
                    db, project_id=project.id, files=new_files
                )
                updated = log_file_crud.bulk_update_positions(
                    db,
                    [known[p] for p in changes],
                    {p: v[0] for p, v in changes.items()},
                    reenable={p for p, v in changes.items() if v[1]},
                )
                logger.info(
                    "scan project %s(%s): %d new, %d updated",
                    project.name, project.id, inserted, updated,
                )

                if init_load:
                    # Hand back to the consumer thread for processing, reusing the full rule-matching/classification/ingestion chain
                    for path, _name, _pos in new_files:
                        self.queue.put(FileEvent(path=path, action="change"))
                    # Files with an existing cursor but needing historical readback / re-enabling must also trigger one processing pass
                    for path in changes:
                        self.queue.put(FileEvent(path=path, action="change"))

    # ---------- Shutdown ----------
    def _shutdown(self) -> None:
        # Stop collection first so no new events are produced; then flush the last batch of cursors
        self.collector.stop()
        self.container_tailer.stop()
        self.notifier.stop()
        self.queue.put(_SENTINEL)
        if self._consumer_thread is not None:
            self._consumer_thread.join(timeout=5)

        # The buffer may still hold unpersisted cursors: flush once after the consumer thread stops,
        # otherwise the next start re-reads from the old cursor (duplicate ingestion rather than data loss, but still to be avoided)
        try:
            flushed = cursor_buffer.buffer.flush()
            if flushed:
                logger.info("flushed %d cursor row(s) on shutdown", flushed)
        except Exception as exc:  # noqa: BLE001 the shutdown path must not raise
            logger.warning("final cursor flush failed: %s", exc)
        if self._heartbeat_thread is not None:
            self._heartbeat_thread.join(timeout=5)
        logger.info("worker stopped")

    def _handle_stop(self, signum, frame) -> None:  # noqa: ARG002
        logger.info("received stop signal %s, shutting down", signum)
        self._running = False

    def stop(self) -> None:
        """Graceful stop."""
        self._running = False


worker = Worker()
