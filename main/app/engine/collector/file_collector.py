# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""File log collector: watches for file create/modify/delete and pushes the file path and action type to the processing queue.

The collection layer only does event listening and pushing (no business judgment, no database operations);
file registration, incremental reading, rule matching, splitting/classification, and persistence are all done by the processor module.

Two backends, auto-selected at startup:
- native: watchdog's Observer (Linux inotify / Windows ReadDirectoryChangesW), event-driven
- polling: self-written polling thread, using os.scandir stack-based recursion and directly reading DirEntry's stat

Why not watchdog's PollingObserver: it uses DirectorySnapshot internally;
although it uses scandir to list directories, it calls os.stat once more per path, discarding the DirEntry cache.
On Docker Desktop's 9p mounts each stat is ~480µs, effectively throwing away more than double the cost.
This polling implementation relies only on DirEntry and needs no extra system calls.
"""

import os
import threading
import time
from collections import defaultdict
from queue import Queue

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from app.schemas.collect_schema import FileEvent
from core.config import settings
from utils.logger import get_logger

logger = get_logger("file_collector")

# Probe timeout: after writing the probe file, if no event arrives within this time, event notification is judged unavailable
_PROBE_TIMEOUT = 1.5


class _EventSink:
    """Turns (path, action) into a queue item, with debouncing.

    Shared by the watchdog event handler and the polling thread, avoiding two duplicate sets of logic.
    """

    def __init__(self, queue: Queue, debounce_delay: float) -> None:
        self.queue = queue
        self.debounce_delay = debounce_delay
        self._last_event_time: dict[str, float] = defaultdict(float)
        # During probing a file is already created but the event has not arrived yet: keep it out of the queue within the window, so "delete" is
        # not treated by the processor as a real event
        self._probe_prefix = ".log_sentry_probe_"

    def _is_duplicate(self, path: str) -> bool:
        now = time.time()
        if now - self._last_event_time[path] < self.debounce_delay:
            return True
        self._last_event_time[path] = now
        return False

    def emit(self, path: str, action: str) -> None:
        path = os.path.normpath(path)
        # Probe files do not enter the collection queue: it is only a temporary file, and collecting/deleting it would cause meaningless events
        if os.path.basename(path).startswith(self._probe_prefix):
            return
        if self._is_duplicate(path):
            return
        self.queue.put(FileEvent(path=path, action=action))


class _WatchdogHandler(FileSystemEventHandler):
    """watchdog event handler: only converts events and hands them to the sink to push into the queue."""

    def __init__(self, sink: _EventSink) -> None:
        super().__init__()
        self.sink = sink

    @staticmethod
    def _to_str(path: bytes | str) -> str:
        """watchdog event paths may be bytes; uniformly convert to str."""
        return os.fsdecode(path) if isinstance(path, bytes) else path

    def on_created(self, event) -> None:
        if event.is_directory:
            return
        self.sink.emit(self._to_str(event.src_path), "change")

    def on_modified(self, event) -> None:
        if event.is_directory:
            return
        self.sink.emit(self._to_str(event.src_path), "change")

    def on_deleted(self, event) -> None:
        if event.is_directory:
            return
        self.sink.emit(self._to_str(event.src_path), "delete")

    def on_moved(self, event) -> None:
        if event.is_directory:
            return
        self.sink.emit(self._to_str(event.src_path), "delete")
        self.sink.emit(self._to_str(event.dest_path), "change")


class _NativeBackend:
    """Event-driven backend: watchdog Observer."""

    name = "native"

    def __init__(self, sink: _EventSink) -> None:
        self.observer = Observer()
        self.handler = _WatchdogHandler(sink)

    def schedule(self, root: str) -> None:
        self.observer.schedule(self.handler, path=root, recursive=True)

    def start(self) -> None:
        self.observer.start()

    def stop(self) -> None:
        self.observer.stop()
        self.observer.join()


# File fingerprint: (size, mtime_ns, inode)
_Fingerprint = tuple[int, int, int]


class _PollingBackend:
    """Polling backend: scandir stack-based recursion + DirEntry.stat, without os.walk / DirectorySnapshot.

    Saves a {path: fingerprint} snapshot each round, comparing with the previous round to derive create/modify/delete.
    The first poll only establishes a baseline, producing no events (to avoid pushing all historical files at startup).
    """

    name = "polling"

    def __init__(self, sink: _EventSink, interval: float) -> None:
        self.sink = sink
        self.interval = max(0.05, float(interval))
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._roots: list[str] = []
        self._snapshot: dict[str, _Fingerprint] = {}
        # Duration (seconds) of this round's traversal, for observing in logs whether polling keeps pace
        self.last_pass_seconds = 0.0
        # Actual polling cycle (interval + this round's duration), reported as collection latency
        self.last_cycle_seconds = 0.0

    # ---------- Lifecycle ----------
    def schedule(self, root: str) -> None:
        self._roots.append(root)

    def start(self) -> None:
        if not self._roots:
            return
        # Establish the baseline first, to avoid pushing existing historical files as "created"
        self._snapshot = self._take_snapshot()
        logger.info(
            "polling baseline: %d file(s) in %.2fs",
            len(self._snapshot),
            self.last_pass_seconds,
        )
        self._thread = threading.Thread(target=self._loop, name="file-poll", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=5)
            self._thread = None

    # ---------- Traversal ----------
    def _take_snapshot(self) -> dict[str, _Fingerprint]:
        """Stack-based recursion, relying only on DirEntry.

        On Windows DirEntry.stat() directly reuses data returned by FindFirstFile, with no extra
        system call; on Linux it does one stat, but with the dentry cache. Both are cheaper than per-path os.stat.
        """
        started = time.monotonic()
        snapshot: dict[str, _Fingerprint] = {}
        stack = list(self._roots)
        while stack:
            directory = stack.pop()
            try:
                with os.scandir(directory) as entries:
                    for entry in entries:
                        try:
                            if entry.is_dir(follow_symlinks=False):
                                stack.append(entry.path)
                                continue
                            stat = entry.stat(follow_symlinks=False)
                        except OSError:
                            # Deleted mid-traversal or insufficient permission: skip, check again next round
                            continue
                        snapshot[entry.path] = (
                            stat.st_size,
                            stat.st_mtime_ns,
                            stat.st_ino,
                        )
            except OSError as exc:
                # Root directory temporarily unavailable (mount disconnected, deleted) does not stop polling; retry next round
                logger.debug("scan skipped %s: %s", directory, exc)
        self.last_pass_seconds = time.monotonic() - started
        return snapshot

    # ---------- Polling thread ----------
    def _loop(self) -> None:
        while not self._stop.wait(self.interval):
            try:
                self._poll_once()
            except Exception as exc:  # noqa: BLE001 a single round's failure must not let the collection thread exit
                logger.exception("poll pass failed: %s", exc)
                self._stop.wait(min(30, self.interval * 5))

    def _poll_once(self) -> None:
        started = time.monotonic()
        current = self._take_snapshot()
        previous = self._snapshot
        self._snapshot = current

        for path, fingerprint in current.items():
            old = previous.get(path)
            if old is None or old != fingerprint:
                self.sink.emit(path, "change")

        for path in previous.keys() - current.keys():
            self.sink.emit(path, "delete")

        # Actual cycle = polling interval + this round's duration. This is the max wait from a new log being written to disk until it is discovered,
        # reported to the home page to display "collection latency"
        self.last_cycle_seconds = (time.monotonic() - started) + self.interval

        if self.last_pass_seconds > self.interval:
            # A round takes longer than the configured period, so the actual interval is passively stretched; warn once to help judge whether to narrow the scope
            logger.warning(
                "poll pass took %.1fs (interval %.1fs, %d files)",
                self.last_pass_seconds,
                self.interval,
                len(current),
            )


class FileCollector:
    """Watches the given root directories and pushes file events (path + action type) to the processing queue."""

    def __init__(self, queue: Queue, debounce_delay: float = 0.3) -> None:
        self.queue = queue
        self.debounce_delay = debounce_delay
        self._sink = _EventSink(queue, debounce_delay)
        self._backend: _NativeBackend | _PollingBackend | None = None
        # Whether the observer really started. When all root directories are invalid, start() returns early,
        # so the process is alive but not collecting; external callers judge based on this as well
        self.started = False

    # ---------- Mode selection ----------
    @staticmethod
    def _forced_mode() -> str | None:
        """The backend forcibly specified by config; returns None meaning auto-detect."""
        mode = (settings.collector_watch_mode or "auto").strip().lower()
        if mode in ("native", "polling"):
            return mode
        return None

    # ---------- Lifecycle ----------
    def start(self, roots: list[str]) -> None:
        """The list of roots to watch is queried from the database by the upper layer (worker) and passed in."""
        valid = []
        for root in roots:
            if not root or not os.path.isdir(root):
                logger.warning("skip invalid watch root: %s", root)
                continue
            valid.append(root)

        if not valid:
            logger.warning("no valid root to watch")
            return

        forced = self._forced_mode()
        if forced == "polling":
            self._backend = self._start_polling(valid, reason="configured")
        elif forced == "native":
            self._backend = self._start_native(valid)
        else:
            self._backend = self._start_auto(valid)

        self.started = True
        logger.info(
            "file collector started, backend=%s, %d root(s)",
            self._backend.name,
            len(valid),
        )

    def stop(self) -> None:
        if not self.started or self._backend is None:
            return
        self._backend.stop()
        self.started = False
        logger.info("file collector stopped")

    # ---------- Status reporting ----------
    @property
    def backend_name(self) -> str:
        return self._backend.name if self._backend else "none"

    def latency_seconds(self) -> float:
        """Max wait for a new log from being written to disk until it is discovered (seconds).

        The native backend is pushed by the kernel, latency is millisecond-level, reported as 0.001.
        The polling backend uses the previous round's actual cycle; before a full round completes, falls back to the configured interval.
        """
        backend = self._backend
        if backend is None:
            return 0.0
        if isinstance(backend, _PollingBackend):
            return backend.last_cycle_seconds or backend.interval
        return 0.001

    # ---------- Backend startup ----------
    def _start_native(self, roots: list[str]) -> _NativeBackend:
        backend = _NativeBackend(self._sink)
        for root in roots:
            backend.schedule(root)
            logger.info("watching root: %s", root)
        backend.start()
        return backend

    def _start_polling(self, roots: list[str], *, reason: str) -> _PollingBackend:
        backend = _PollingBackend(self._sink, settings.collect_poll_interval)
        for root in roots:
            backend.schedule(root)
            logger.info("watching root: %s", root)
        if reason == "probe":
            logger.warning(
                "native file events unavailable on %s (Docker Desktop bind mount?), "
                "falling back to polling",
                roots[0],
            )
        backend.start()
        return backend

    def _start_auto(self, roots: list[str]):
        """Try event-driven first; fall back to polling if no events are detected.

        Probe each root directory: as long as any one receives events, keep using the native backend
        (watchdog automatically degrades to a polling emitter for mount points that receive no events,
        but this project's directories usually share the same source, so only a total failure triggers full degradation).
        """
        native = _NativeBackend(self._sink)
        try:
            for root in roots:
                native.schedule(root)
            native.start()
            if self._probe(roots):
                for root in roots:
                    logger.info("watching root: %s", root)
                return native
        except Exception as exc:  # noqa: BLE001 a probe exception is treated as unavailable
            logger.warning("native observer probe raised: %s", exc)

        try:
            native.stop()
        except Exception:  # noqa: BLE001 already on the degradation path, ignore cleanup exceptions
            pass
        return self._start_polling(roots, reason="probe")

    def _probe(self, roots: list[str]) -> bool:
        """Write a temporary file in the directory to monitor and append content, to see whether an event is received.

        Must probe in a **subdirectory**. Docker Desktop's 9p mount only relays
        events for the root directory itself; appends inside subdirectories receive no notification; probing only at the root yields a false positive,
        which then wrongly selects the native backend so subdirectory logs are never collected.
        """
        received = threading.Event()
        probe_file: str | None = None
        created: str | None = None

        def watch(path: str, action: str) -> None:
            if probe_file and os.path.normpath(path) == os.path.normpath(probe_file):
                received.set()

        sink = self._sink
        original = sink.emit
        sink.emit = watch  # type: ignore[method-assign]
        try:
            for root in roots:
                for probe_dir in self._probe_dirs(root):
                    probe_file = os.path.join(probe_dir, f"{sink._probe_prefix}{os.getpid()}")
                    try:
                        with open(probe_file, "w", encoding="utf-8") as handle:
                            handle.write("probe\n")
                        created = probe_file
                        # Append once: real log writes are appends; testing only "create" would miss
                        # the half-working state of "new-create visible, subsequent appends invisible"
                        with open(probe_file, "a", encoding="utf-8") as handle:
                            handle.write("probe2\n")
                    except OSError as exc:
                        logger.debug("probe write failed on %s: %s", probe_dir, exc)
                        probe_file = None
                        continue
                    if received.wait(_PROBE_TIMEOUT):
                        return True
                    probe_file = None
            return False
        finally:
            sink.emit = original  # type: ignore[method-assign]
            if created:
                try:
                    os.remove(created)
                except OSError:
                    pass

    @staticmethod
    def _probe_dirs(root: str, limit: int = 3) -> list[str]:
        """Pick a few representative directories: deepest-level subdirectories first, then the root directory.

        Only pick a few directories, to avoid the probe itself taking time on hundreds of thousands of files.
        """
        found: list[str] = []
        try:
            with os.scandir(root) as entries:
                for entry in entries:
                    if len(found) >= limit:
                        break
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            found.append(entry.path)
                    except OSError:
                        continue
        except OSError:
            pass
        # Subdirectories first; fall back to the root directory only if there are none
        return found or [root]
