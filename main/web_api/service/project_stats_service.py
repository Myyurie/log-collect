# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Project statistics: monitored file count / last update (for the project list) and file details.

"Monitored files" are computed live per the project's **current** filename matching rule, not by directly counting log_file rows:
after a rule change the DB retains files registered under the old rule, so counting by the DB would be too high.

Data source for "last update":
- File type: the project's latest log_file.updated_at (cursor advancing counts as an update)
- Container type: the collected_at of the project's latest log (container logs do not produce log_file rows)

File details additionally carry the log record count per file; the container type returns an empty list.
"""

import re
import threading
import time
from datetime import datetime

from sqlalchemy import func, text
from sqlalchemy.orm import Session

from models.log_file import LogFile
from models.log_record import LogRecord
from models.rule_engine import RuleEngine

from web_api.crud.rule_engine_crud import rule_engine_crud

# Detail pagination page-size cap, preventing callers from passing an oversized limit that blows up the response
MAX_PAGE_SIZE = 200

# In-process cache for monitored file count / last update.
# The computation pulls the whole project's log_file and runs the filename regex per item in Python; recomputing per request
# on a project with 100k files is hundreds of milliseconds. The list page is insensitive to "at most 60 seconds stale", so cache it.
# Forcibly invalidated by project_service when a project is edited (changing the rule changes the filtered count).
_CACHE_TTL_SECONDS = 60.0
_cache_lock = threading.Lock()
# project_id -> (write-time monotonic, file count, last update)
_stats_cache: dict[str, tuple[float, int, datetime | None]] = {}


def _cache_get(project_id: str, now: float):
    entry = _stats_cache.get(project_id)
    if entry is None or now - entry[0] >= _CACHE_TTL_SECONDS:
        return None
    return entry[1], entry[2]


def _cache_set(project_id: str, count: int, latest: datetime | None) -> None:
    with _cache_lock:
        _stats_cache[project_id] = (time.monotonic(), count, latest)


def invalidate_project_stats(*project_ids: str) -> None:
    """Clear the statistics cache for the specified projects; the next list request forces recomputation.

    Note: the cache is in-process; in a multi-worker deployment only the current process is invalidated, and the other processes keep the old value for up to TTL.
    """
    if not project_ids:
        return
    with _cache_lock:
        for project_id in project_ids:
            _stats_cache.pop(project_id, None)


def _in_clause(prefix: str, items: list[str]) -> tuple[str, dict]:
    """Expand an id list into a bound-parameterized IN clause, avoiding concatenating user data."""
    return (
        ", ".join(f":{prefix}{i}" for i in range(len(items))),
        {f"{prefix}{i}": item for i, item in enumerate(items)},
    )


def _latest_rules(db: Session, project_ids: list[str]) -> dict[str, list[RuleEngine]]:
    """Batch fetch the latest-version rule rows of each project, grouped by project_id.

    Querying per project degenerates into N requests; here fetch once and take the max per group by version.
    """
    if not project_ids:
        return {}
    clause, params = _in_clause("rp", project_ids)
    rows = (
        db.query(RuleEngine)
        .from_statement(
            text(
                "SELECT * FROM rule_engine FINAL "
                f"WHERE project_id IN ({clause}) "
                "ORDER BY project_id, version DESC"
            )
        )
        .params(**params)
        .all()
    )
    grouped: dict[str, list[RuleEngine]] = {}
    for row in rows:
        grouped.setdefault(row.project_id, []).append(row)
    return grouped


def _matcher_for(rules: list[RuleEngine]) -> re.Pattern | None:
    """The project's currently effective filename matching regex.

    Consistent with the collection side (app/crud/rule_engine_crud.compile_patterns):
    - Only enabled rules count
    - An empty filename_pattern = match all files (compiled to `.*`)
    - Multiple rules take the union (collect if any one matches)
    Returns None when there is no usable rule at all; the caller handles it as "matches no files".
    """
    patterns: list[re.Pattern] = []
    for rule in rules:
        if not rule.enabled:
            continue
        try:
            patterns.append(re.compile((rule.filename_pattern or "").strip() or ".*"))
        except re.error:
            continue
    if not patterns:
        return None
    if len(patterns) == 1:
        return patterns[0]

    class _Any:
        """Union matcher for multiple rules, exposing only search."""

        def search(self, name: str):
            return any(p.search(name) for p in patterns)

    return _Any()  # type: ignore[return-value]


def monitored_counts(
    db: Session, projects: list
) -> tuple[dict[str, int], dict[str, datetime | None]]:
    """Batch-compute each project's monitored file count and last update time.

    Returns (file count, last update). For the container type the file count is -1; the frontend shows `/`.
    Projects hitting the in-process cache are reused directly; only missed/expired projects are queried and recomputed.
    """
    counts: dict[str, int] = {}
    latest: dict[str, datetime | None] = {}
    if not projects:
        return counts, latest

    now = time.monotonic()
    missing: list = []
    for project in projects:
        hit = _cache_get(project.id, now)
        if hit is None:
            missing.append(project)
        else:
            counts[project.id], latest[project.id] = hit
    if not missing:
        return counts, latest

    file_projects = [p for p in missing if (p.source_type or "file") == "file"]
    if file_projects:
        pids = [p.id for p in file_projects]
        rules_by_project = _latest_rules(db, pids)

        clause, params = _in_clause("fp", pids)
        # Take only the three needed columns and return bare tuples: the SELECT * ORM path constructs an object
        # for each file, which is hundreds of milliseconds at 100k files—the main cause of list lag
        rows = db.execute(
            text(
                "SELECT project_id, filename, updated_at FROM log_file FINAL "
                f"WHERE project_id IN ({clause}) AND enable = 1"
            ),
            params,
        ).all()

        files_by_project: dict[str, list[tuple[str, datetime | None]]] = {}
        for pid, filename, updated_at in rows:
            files_by_project.setdefault(pid, []).append((filename, updated_at))

        for project in file_projects:
            files = files_by_project.get(project.id, [])
            matcher = _matcher_for(rules_by_project.get(project.id, []))
            # No usable rule: the collection side will not collect either, so count as 0 here
            if matcher is None:
                count, last = 0, None
            else:
                matched = [f for f in files if matcher.search(f[0] or "")]
                count = len(matched)
                last = max((f[1] for f in matched if f[1]), default=None)
            counts[project.id] = count
            latest[project.id] = last
            _cache_set(project.id, count, last)

    for project in missing:
        if (project.source_type or "file") == "container":
            counts[project.id] = -1
            last = (
                db.query(func.max(LogRecord.collected_at))
                .filter(LogRecord.project_id == project.id)
                .scalar()
            )
            latest[project.id] = last
            _cache_set(project.id, -1, last)
    return counts, latest


def list_files(
    db: Session,
    project,
    *,
    skip: int = 0,
    limit: int = 20,
    keyword: str | None = None,
) -> tuple[list[dict], int]:
    """File details under the project matching the current rule, paginated return (current page, total).

    keyword does case-insensitive substring matching on the **filename** (the user's * ? are treated literally,
    no wildcard expansion—the search box semantics here is "find files whose name contains this string").
    """
    if (project.source_type or "file") != "file":
        return [], 0

    rule = rule_engine_crud.get_by_project(db, project.id)
    matcher = _matcher_for([rule] if rule is not None else [])
    if matcher is None:
        return [], 0

    files = (
        db.query(LogFile)
        .from_statement(
            text("SELECT * FROM log_file FINAL WHERE project_id = :pid AND enable = 1")
        )
        .params(pid=project.id)
        .all()
    )
    matched = [f for f in files if matcher.search(f.filename or "")]

    keyword = (keyword or "").strip().lower()
    if keyword:
        matched = [f for f in matched if keyword in (f.filename or "").lower()]

    matched.sort(key=lambda f: f.updated_at or datetime.min, reverse=True)
    total = len(matched)
    page = matched[skip : skip + limit]

    counts = _record_counts(db, project.id, [f.id for f in page])
    items = [
        {
            "id": f.id,
            "filename": f.filename,
            "host_path": _host_path(project, f),
            "updated_at": f.updated_at,
            "record_count": counts.get(f.id, 0),
        }
        for f in page
    ]
    return items, total


def _record_counts(db: Session, project_id: str, file_ids: list[str]) -> dict[str, int]:
    """Number of logs already ingested per file, fetched in a single grouped query."""
    if not file_ids:
        return {}
    clause, params = _in_clause("fid", file_ids)
    rows = db.execute(
        text(
            "SELECT file_id, count() FROM log_record "
            f"WHERE project_id = :pid AND file_id IN ({clause}) "
            "GROUP BY file_id"
        ),
        {"pid": project_id, **params},
    ).all()
    return {row[0]: int(row[1]) for row in rows}


def _host_path(project, log_file: LogFile) -> str:
    """In-container path -> real host path.

    Collection-side mount relation: <project.root_path> -> /app/collection/<project_id>;
    replacing that prefix in the path with root_path gives the host path. When the prefix does not match, return as-is.
    """
    root = (project.root_path or "").rstrip("/\\")
    if not root:
        return log_file.path
    marker = f"/app/collection/{project.id}"
    path = log_file.path or ""
    idx = path.find(marker)
    if idx < 0:
        return path
    rest = path[idx + len(marker):].lstrip("/")
    sep = "\\" if "\\" in root else "/"
    return f"{root}{sep}{rest.replace('/', sep)}" if rest else root
