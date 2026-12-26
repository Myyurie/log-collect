# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""File event handler: consumes file events from the collection queue.

Responsibilities: resolve the file's project -> register log_file / disable on delete -> incremental read ->
rule matching -> splitting -> time parsing -> classification matching -> persist log_record.
"""

import codecs
import os
from datetime import datetime

from sqlalchemy.orm import Session

from core.config import settings
from core.database import get_db
from app.engine import cursor_buffer
from app.crud import (
    log_classification_crud,
    log_file_crud,
    log_record_crud,
    project_crud,
    rule_engine_crud,
)
from app.engine.processor import classifier, parser
from app.schemas.collect_schema import FileEvent
from utils.logger import get_logger

logger = get_logger("processor")

# Chunk read size (bytes); batch persist count. Together they bound peak processing memory,
# independent of file size: a 1G and a 100G file use the same amount.
CHUNK_SIZE = 8 * 1024 * 1024
BATCH_SIZE = 10_000


def find_project_by_path(db: Session, path: str) -> str | None:
    """Resolve the project ID from the collection path; returns only enabled projects.

    Convention: project logs are mounted under <collect_root>/<project_id>/;
    the file's project is identified directly by the first directory name after collect_root in the path, with no path-prefix matching.
    The mapping from host path to collect_root/<project_id> is handled externally (docker run -v).

    Project deletion is a soft delete (enabled flipped to 0, row retained), so enabled must be checked here:
    otherwise a deleted project would still be considered valid and new logs would keep being ingested as long as the watch is unchanged.
    """
    root = os.path.normpath(settings.collect_root)
    segments = os.path.normpath(path).split(os.sep)
    root_segments = root.split(os.sep)

    if segments[: len(root_segments)] != root_segments:
        return None
    remainder = segments[len(root_segments) :]
    if not remainder:
        return None

    project_id = remainder[0]
    project = project_crud.get(db, project_id)
    # Use not rather than != 1: enabled is a UInt8 client-side default; historical rows may be NULL
    if project is None or not project.enabled:
        logger.debug("project %s missing or disabled (path %s), skip", project_id, path)
        return None
    return project_id


def _iter_entries(
    path: str, position: int, split_pattern: str | None, chunk_size: int = CHUNK_SIZE
):
    """Read the file incrementally in chunks; returns (entry generator, get_cursor).

    - Reads chunk_size bytes each time; a fragment at the end of a chunk with no separator is carried to the start of the next chunk before splitting,
      so the same log line is not cut into two by the chunk boundary;
    - After reading to the end of file, the remaining fragment is produced as the last complete entry;
    - File truncation (size < position) is not re-read; the cursor aligns directly to the current end;
    - If the file does not exist, nothing is produced and the cursor does not move;
    - get_cursor returns the new cursor after the generator is exhausted (the byte offset actually consumed);
      if an exception occurs midway and the generator is not exhausted, the cursor stays at the start value and the next event re-reads from the beginning (at-least-once).
    """
    state = {"cursor": position}

    def gen():
        try:
            size = os.path.getsize(path)
        except OSError:
            return
        if size < position:
            state["cursor"] = size
            return

        decoder = codecs.getincrementaldecoder(settings.file_encoding)("replace")
        tail = ""
        consumed = position
        with open(path, "rb") as f:
            f.seek(position)
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                consumed += len(chunk)
                text = tail + decoder.decode(chunk)
                entries, tail = parser.split_stream(text, split_pattern)
                yield from entries

        # EOF: the remaining tail is the last entry
        final_text = tail + decoder.decode(b"", final=True)
        if final_text.strip():
            yield final_text.strip()
        state["cursor"] = consumed

    return gen(), lambda: state["cursor"]


def _handle_delete(db: Session, project_id: str, path: str) -> None:
    obj = log_file_crud.get_by_path(db, project_id, path)
    if obj is None:
        return
    # The buffer may still hold a cursor row for the same file: discard it first, and align the version to no lower than it,
    # otherwise the disable row and the buffer row have the same version and ReplacingMergeTree keeps one at random
    buffered_version = cursor_buffer.buffer.discard(obj.id)
    if buffered_version is not None and buffered_version > (obj.version or 0):
        obj.version = buffered_version
    if obj.enable:
        log_file_crud.disable(db, obj)
        logger.info("file deleted, disabled: %s", path)


def _handle_change(db: Session, project_id: str, path: str) -> None:
    filename = os.path.basename(path)

    # register is idempotent: for an already-registered file it returns the old row from the DB without changing fields,
    # so layering the buffered cursor on top here is safe.
    obj = log_file_crud.register(
        db,
        project_id=project_id,
        path=path,
        filename=filename,
        last_position=0,
    )
    # The cursor may still be in the in-memory buffer and not yet persisted: the buffered value must take priority,
    # otherwise the next event for the same file re-reads from the old cursor, causing duplicate ingestion.
    buffered = cursor_buffer.buffer.position_of(obj.id)
    position = buffered if buffered is not None else (obj.last_position or 0)

    # Rule matching (rules with enabled=1 in the DB, take the highest priority)
    rule = rule_engine_crud.match_by_filename(db, project_id, filename)
    if rule is None:
        logger.debug("no rule matched for %s, skip", filename)
        # No rule: advance the cursor directly to the current end, to avoid reading back all history when a rule is configured later
        try:
            size = os.path.getsize(path)
        except OSError:
            return
        if size != position:
            _queue_cursor(obj, size)
        return

    # Preload classification rules once per file to avoid querying per entry
    classifications = log_classification_crud.list_enabled(db, project_id)

    # Split + classify + batch persist
    entries, get_cursor = _iter_entries(path, position, rule.split_pattern)
    records: list[dict] = []
    total = 0
    for entry in entries:
        ts, entry = parser.parse_timestamp(entry, rule, filename, path)
        # After splitting it may be a pure separator line/whitespace (an intermediate state of multi-write appends); no body, not ingested
        if not entry.strip():
            continue
        classification, level, level_value = classifier.match(classifications, entry)
        if classification is None:
            level = rule.default_level or level
            level_value = classifier.level_value_for(level)

        records.append(
            {
                "project_id": project_id,
                "file_id": obj.id,
                "rule_id": rule.id,
                "classification_id": (
                    classification.id if classification else None
                ),
                "timestamp": ts,
                "collected_at": datetime.now(),
                "level": level,
                "level_value": level_value,
                "content": entry,
                "message": None,  # no cleaning for now
                "filename": filename,
                "extra": None,
            }
        )

        if len(records) >= BATCH_SIZE:
            log_record_crud.create_many(db, records)
            total += len(records)
            records = []

    if records:
        log_record_crud.create_many(db, records)
        total += len(records)

    _queue_cursor(obj, get_cursor())
    if total:
        logger.info("ingested %d record(s) from %s", total, filename)


def _queue_cursor(obj, position: int) -> None:
    """Write the cursor advance into the batch buffer instead of one INSERT per entry.

    log_file is a ReplacingMergeTree; a single INSERT adds one data part.
    When logs are active (thousands of files) with dozens of single INSERTs per second, the part count runs out of control.
    """
    cursor_buffer.buffer.push(
        id=obj.id,
        project_id=obj.project_id,
        path=obj.path,
        filename=obj.filename,
        filename_pattern=obj.filename_pattern,
        enable=obj.enable,
        last_position=position,
        created_at=obj.created_at,
        version=(obj.version or 0) + 1,
    )


def handle_event(event: FileEvent) -> None:
    """Handle a single file event: change=register+incremental collect+persist, delete=disable record."""
    with get_db() as db:
        project_id = find_project_by_path(db, event.path)
        if project_id is None:
            logger.debug("no project matched for %s, skip", event.path)
            return

        path = os.path.normpath(event.path)
        if event.action == "delete":
            _handle_delete(db, project_id, path)
        else:
            _handle_change(db, project_id, path)
