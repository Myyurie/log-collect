# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""ClickHouse database engine, session factory, connection pool, and initialization."""

from contextlib import contextmanager

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from core.config import settings
from utils.logger import get_logger

logger = get_logger("database")

# ClickHouse engine (native protocol); the underlying connection pool is maintained automatically
engine = create_engine(
    settings.clickhouse_url,
    pool_size=settings.clickhouse_pool_size,
    pool_recycle=settings.clickhouse_pool_recycle,
    echo=False,  # SQL logging goes through utils.sql_logger (with timing, written to file); don't use echo
)

# When SQL_ECHO=true in .env, all SQL is logged to logs/sql.log as soon as the process starts
# At runtime you can also toggle it at any time with utils.sql_logger.enable_sql_logging() / disable_sql_logging()
if settings.sql_echo:
    from utils.sql_logger import enable_sql_logging

    enable_sql_logging(engine)

# Session factory: used by the business layer through crud; do not manipulate directly
# expire_on_commit=False: ClickHouse has no RETURNING, so nothing is re-queried after commit,
# avoiding DetachedInstanceError when accessing object attributes after the session closes.
SessionLocal = sessionmaker(
    bind=engine, autocommit=False, autoflush=False, expire_on_commit=False
)


@contextmanager
def get_db():
    """Provide a database session context, released when done."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _ensure_database() -> None:
    """Ensure the target database exists (the ClickHouse dialect doesn't support CREATE DATABASE IF NOT EXISTS, so execute via the native driver)."""
    from clickhouse_driver import Client

    client = Client(
        host=settings.clickhouse_host,
        port=settings.clickhouse_port,
        user=settings.clickhouse_user,
        password=settings.clickhouse_password,
    )
    try:
        client.execute(
            f"CREATE DATABASE IF NOT EXISTS {settings.clickhouse_database}"
        )
        logger.info("database ensured: %s", settings.clickhouse_database)
    finally:
        client.disconnect()


# Schema patches for existing tables: ClickHouse's create_all only creates missing tables,
# it does not add columns or change the types/defaults of existing columns.
# - ADD: add a column
# - MODIFY: change a column's type (e.g. String -> Nullable(String): a plain String column cannot store NULL)
# Values stay as ClickHouse type expressions, consistent with the definitions in models.
_COLUMN_PATCHES: list[tuple[str, str, str, str]] = [
    ("project", "source_type", "ADD", "String DEFAULT 'file'"),
    ("project", "init_load_max", "ADD", "Int64 DEFAULT 0"),
    ("log_classification", "keyword_mode", "ADD", "String DEFAULT 'any'"),
    ("log_classification", "match_pattern", "MODIFY", "Nullable(String)"),
    ("app_heartbeat", "latency_ms", "ADD", "Int64 DEFAULT 0"),
    ("log_analysis_report", "keywords", "ADD", "Nullable(String)"),
    # Date format list (a JSON array string); old projects are empty and still parsed via the legacy fields
    ("rule_engine", "date_formats", "ADD", "Nullable(String)"),
    # Notification config enabled/disabled: independent of enabled (the deletion flag); old configs default to enabled
    ("notification_config", "active", "ADD", "UInt8 DEFAULT 1"),
    # Smart date-from-filename toggle (0/1); old rules default to off
    ("rule_engine", "smart_date_enabled", "ADD", "UInt8 DEFAULT 0"),
    # Custom path date format (strptime); only used when smart date is off
    ("rule_engine", "path_date_format", "ADD", "Nullable(String)"),
]


def _apply_column_patches() -> None:
    from clickhouse_driver import Client

    client = Client(
        host=settings.clickhouse_host,
        port=settings.clickhouse_port,
        user=settings.clickhouse_user,
        password=settings.clickhouse_password,
        database=settings.clickhouse_database,
    )
    try:
        for table, column, action, definition in _COLUMN_PATCHES:
            if action == "ADD":
                client.execute(
                    f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {column} {definition}"
                )
            else:
                client.execute(
                    f"ALTER TABLE {table} MODIFY COLUMN IF EXISTS {column} {definition}"
                )
            logger.info("column %s: %s.%s", action.lower(), table, column)
    finally:
        client.disconnect()


def init_db() -> None:
    """Automatically initialize the database at startup: create database + create tables (only if missing) + patch columns."""
    import models  # noqa: F401  Ensure all models are registered with Base.metadata

    _ensure_database()

    inspector = inspect(engine)
    existing = set(inspector.get_table_names())

    tables = list(models.Base.metadata.tables.values())
    to_create = [t for t in tables if t.name not in existing]

    if to_create:
        logger.info(
            "creating %d/%d tables: %s",
            len(to_create),
            len(tables),
            ", ".join(t.name for t in to_create),
        )
        models.Base.metadata.create_all(bind=engine, tables=to_create)
        logger.info("database initialized")
    else:
        logger.info("all %d tables already exist", len(tables))

    # Existing tables can only be missing new columns; the table-creation path doesn't need this (create_all already includes all columns)
    _apply_column_patches()
