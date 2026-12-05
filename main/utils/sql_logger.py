# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""SQL logging: records every actually-executed SQL statement and its duration.

Two ways to enable (mutually compatible; only one listener is attached per engine):

1. `SQL_ECHO=true` in `.env` (default false) — global logging from process start;
   `core/database.py` calls `enable_sql_logging()` after creating the engine.
2. Called manually anywhere in code — all SQL after `enable_sql_logging()` is logged;
   `disable_sql_logging()` turns it off. Good for temporarily debugging a code path.

By default the `%(name)s` placeholders are replaced with actual values, so the output
can be pasted directly into a ClickHouse client to run; `inline_params=False` falls back
to a two-part "SQL + params" form (easier to read when values are very long).

Does not use `create_engine(echo=True)`: that path outputs via the `sqlalchemy.engine` logger
to stdout, doesn't go to this project's log files, and carries no duration.

Security note: SQL parameters are logged verbatim, including sensitive fields like password_hash.
Keep this disabled in production.
"""

import re
import time

from sqlalchemy import event
from sqlalchemy.engine import Engine

from utils.logger import get_logger

# Marker for an attached listener, avoids duplicate enable logging the same SQL multiple times
_ATTACHED_FLAG = "_logexpose_sql_logging"
_LISTENERS_ATTR = "_logexpose_sql_listeners"
_TIME_ATTR = "_logexpose_sql_start"
_INLINE_ATTR = "_logexpose_sql_inline"

# Bound parameter placeholders: SQLAlchemy generates %(name)s style for clickhouse-driver
_PLACEHOLDER_RE = re.compile(r"%\(([^)]+)\)s")

_MAX_INLINE_CHARS = 2000  # skip inlining if the substituted SQL exceeds this length, avoiding a log blow-up from huge IN lists


def _resolve_engine(engine: Engine | None) -> Engine:
    """Use the global engine when none is passed (lazy import to avoid circular dependency with core.database)."""
    if engine is not None:
        return engine
    from core.database import engine as default_engine

    return default_engine


def _format_value(value) -> str:
    """Format a parameter value as a SQL literal."""
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, (list, tuple, set)):
        return "(" + ", ".join(_format_value(v) for v in value) + ")"
    text = str(value).replace("'", "''")  # escape single quotes so it can be executed directly
    return f"'{text}'"


def _inline_params(statement: str, parameters) -> str | None:
    """Replace %(name)s in the SQL with actual values; returns None if it can't be inlined (e.g. a list from executemany).

    Uses functional replacement rather than re.sub's string template: backslashes in values
    must not be treated as escape sequences.
    """
    if not isinstance(parameters, dict):
        return None  # executemany passes a list of dicts; expanding each one is pointless

    def _substitute(match: "re.Match[str]") -> str:
        name = match.group(1)
        if name not in parameters:
            return match.group(0)  # only replace names present in the dict, avoiding literal %(...)s in the SQL
        return _format_value(parameters[name])

    resolved = _PLACEHOLDER_RE.sub(_substitute, statement)
    if len(resolved) > _MAX_INLINE_CHARS:
        return None
    return resolved


def enable_sql_logging(
    engine: Engine | None = None,
    *,
    filename: str = "sql.log",
    level: int = 10,
    inline_params: bool = True,
) -> None:
    """Enable SQL logging; idempotent (repeated calls on the same engine take effect only once).

    engine:        target engine; uses core.database.engine when not passed
    filename:      log file name under logs/; defaults to a separate sql.log (doesn't pollute app.log / web_api.log)
    level:         log level; defaults to DEBUG(10); pass logging.INFO to reduce noise
    inline_params: True outputs the fully substituted SQL (directly executable); False outputs two-part SQL + params
    """
    engine = _resolve_engine(engine)
    if getattr(engine, _ATTACHED_FLAG, False):
        return

    logger = get_logger("sql", filename=filename)
    # Global LOG_LEVEL defaults to INFO, which filters out DEBUG-level SQL records; raise the level when enabling
    if logger.level > level:
        logger.setLevel(level)

    def _before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
        setattr(context, _TIME_ATTR, time.perf_counter())

    def _after_cursor_execute(conn, cursor, statement, parameters, context, executemany):
        elapsed_ms = (
            time.perf_counter() - getattr(context, _TIME_ATTR, time.perf_counter())
        ) * 1000
        sql = " ".join(statement.split())  # collapse newlines and extra spaces so each SQL is one log line

        if getattr(engine, _INLINE_ATTR, True):
            inlined = _inline_params(sql, parameters)
            if inlined is not None:
                logger.log(level, "[%.1fms] %s", elapsed_ms, inlined)
                return
        logger.log(level, "[%.1fms] %s | params=%s", elapsed_ms, sql, parameters)

    event.listen(engine, "before_cursor_execute", _before_cursor_execute)
    event.listen(engine, "after_cursor_execute", _after_cursor_execute)

    setattr(engine, _ATTACHED_FLAG, True)
    setattr(engine, _LISTENERS_ATTR, (_before_cursor_execute, _after_cursor_execute))
    setattr(engine, _INLINE_ATTR, inline_params)
    logger.info(
        "SQL logging enabled -> logs/%s (inline_params=%s)", filename, inline_params
    )


def disable_sql_logging(engine: Engine | None = None) -> None:
    """Disable SQL logging; a no-op if not enabled."""
    engine = _resolve_engine(engine)
    listeners = getattr(engine, _LISTENERS_ATTR, None)
    if not listeners:
        return

    before, after = listeners
    event.remove(engine, "before_cursor_execute", before)
    event.remove(engine, "after_cursor_execute", after)

    setattr(engine, _ATTACHED_FLAG, False)
    setattr(engine, _LISTENERS_ATTR, None)


def sql_logging_enabled(engine: Engine | None = None) -> bool:
    return bool(getattr(_resolve_engine(engine), _ATTACHED_FLAG, False))
