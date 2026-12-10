# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Log record queries: list (multi-condition filtering + pagination) and detail.

log_record is plain MergeTree (not ReplacingMergeTree); the base class's FINAL/version-row logic does not apply,
so queries are built directly with the ORM.
"""

import re
from datetime import datetime

from sqlalchemy import func, or_, text
from sqlalchemy.orm import Session

from models.log_record import LogRecord

# LIKE metacharacters in user input -> match as literals.
# ClickHouse LIKE escapes with a backslash: a literal backslash is written as two, and a backslash is added before % and _.
_USER_LITERALS = str.maketrans({"%": r"\%", "_": r"\_", "\\": r"\\"})

# The list does not return full content, only the first N characters
PREVIEW_LEN = 30


def build_filename_pattern(term: str) -> str:
    """Convert the user-input filename condition into a ClickHouse like pattern string.

    - When it contains `*` (any length, including empty) or `?` (single character), expand as a wildcard;
      positions where the user wrote no wildcard are always matched literally
    - With no wildcard at all, treat as "contains", i.e. `14_error` is equivalent to `*14_error*`
    - `%`, `_`, `\\` are ClickHouse LIKE metacharacters and are always treated as literals

    The return value looks like `'%nginx%'`, **without quotes**; the caller uses it directly as the second argument of like;
    it is issued by SQLAlchemy as a bound parameter; do not manually concatenate SQL literals.
    """
    raw = term.strip()
    # First escape the metacharacters present in the user input; only %/_ appearing in the pattern afterward are wildcards
    pattern = raw.translate(_USER_LITERALS)
    has_wildcard = "*" in raw or "?" in raw
    if has_wildcard:
        pattern = pattern.replace("*", "%").replace("?", "_")
        # Collapse consecutive wildcards to avoid generating a bunch of % from `***`
        pattern = re.sub(r"%+", "%", pattern)
    else:
        # No wildcard = substring match: pad % on both ends; the escapes in the middle are preserved as-is
        pattern = f"%{pattern}%"
    return pattern


def get(db: Session, record_id: str) -> LogRecord | None:
    return db.query(LogRecord).filter(LogRecord.id == record_id).first()


def delete_older_than(db: Session, days: int) -> None:
    """Delete logs whose timestamp is earlier than now - days days ago (ClickHouse async mutation).

    days comes from system config (the service layer ensures > 0 before calling); it is inlined directly as an integer,
    so there is no injection surface. ALTER ... DELETE returns upon commit; the physical delete is done by ClickHouse in the background.
    """
    cutoff = f"now() - toIntervalDay({int(days)})"
    db.execute(text(f"ALTER TABLE log_record DELETE WHERE timestamp < {cutoff}"))
    db.commit()


def list_records(
    db: Session,
    *,
    skip: int = 0,
    limit: int = 20,
    project_id: str | None = None,
    project_ids: set[str] | list[str] | None = None,
    level: str | None = None,
    levels: set[str] | list[str] | None = None,
    keywords: list[str] | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    filename: str | None = None,
    content: str | None = None,
    content_regex: bool = False,
) -> tuple[list[LogRecord], int]:
    """Query logs by multiple conditions, returning (current page, total).

    - project_ids is the permission-narrowed "visible project set"; None means unrestricted (the caller has already judged)
    - When the set is empty return an empty result directly without hitting the DB (ClickHouse's IN () is a syntax error)
    - level is a single level, levels is multiple levels (used by analysis reports); when both are present they both apply
    - The time range filters on the log's own timestamp
    - filename / content are fuzzy matched; content does not support wildcards (literal contains)
    """
    if project_ids is not None:
        allowed = set(project_ids)
        if not allowed:
            return [], 0
        query = db.query(LogRecord).filter(LogRecord.project_id.in_(allowed))
    else:
        query = db.query(LogRecord)
    if project_id:
        query = query.filter(LogRecord.project_id == project_id)
    if level:
        query = query.filter(LogRecord.level == level)
    if levels is not None:
        allowed_levels = set(levels)
        if not allowed_levels:
            return [], 0
        query = query.filter(LogRecord.level.in_(allowed_levels))
    if start_time:
        query = query.filter(LogRecord.timestamp >= start_time)
    if end_time:
        query = query.filter(LogRecord.timestamp <= end_time)
    if filename and filename.strip():
        query = query.filter(func.like(LogRecord.filename, build_filename_pattern(filename)))
    if content and content.strip():
        term = content.strip()
        if content_regex:
            # ClickHouse match() uses RE2 (no catastrophic backtracking); case-insensitivity comes from (?i) in the pattern
            query = query.filter(func.match(LogRecord.content, term))
        else:
            query = query.filter(func.positionCaseInsensitiveUTF8(LogRecord.content, term) > 0)
    if keywords:
        # Multiple keyword groups: any one group matching is sufficient (OR); case-insensitive contains match on the body
        terms = [(kw or "").strip() for kw in keywords]
        terms = [t for t in terms if t]
        if terms:
            query = query.filter(
                or_(
                    *[
                        func.positionCaseInsensitiveUTF8(LogRecord.content, term) > 0
                        for term in terms
                    ]
                )
            )

    total = query.count()
    rows = (
        query.order_by(LogRecord.timestamp.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return rows, total
