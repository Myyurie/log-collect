# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Admin model."""

import uuid
from datetime import datetime

from sqlalchemy import Column

from clickhouse_sqlalchemy.engines import ReplacingMergeTree
from clickhouse_sqlalchemy.types import DateTime, Nullable, String, UInt64, UInt8

from models.base import AutoIDMixin, Base


class Admin(AutoIDMixin, Base):
    __tablename__ = "admin"

    username = Column(String)
    password_hash = Column(String)
    name = Column(Nullable(String))
    email = Column(Nullable(String))
    role = Column(Nullable(String))  # Global role: super / viewer
    project_roles = Column(Nullable(String))  # Project-level permission JSON: {"<project_id>": "super"|"viewer"|"none"}
    enabled = Column(UInt8, default=1)
    # Brute-force protection: lock deadline. Any login attempt during the lock period renews it (now+LOGIN_LOCK_MINUTES),
    # so the account only unlocks after all attempts stop and this time passes; cleared on successful login.
    locked_until = Column(Nullable(DateTime))
    # Plan A fallback: issued tokens carry a ver; if it doesn't match this value, they're all invalidated (incremented on password change/ban/forced logout)
    token_version = Column(UInt64, default=0)
    version = Column(UInt64, default=0)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now)
    last_login_at = Column(Nullable(DateTime))

    __table_args__ = (
        ReplacingMergeTree(version="version", order_by=["id"]),
        {"implicit_returning": False},
    )
