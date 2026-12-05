# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Admin session model: Plan B, supporting single-device logout and refresh token rotation.

ReplacingMergeTree: revocation/rotation both "reuse the original session_id, monotonically increment version, insert a new row";
UPDATE is forbidden (see README key convention 2). The read side takes the row with the largest version.
"""

from datetime import datetime

from sqlalchemy import Column

from clickhouse_sqlalchemy.engines import ReplacingMergeTree
from clickhouse_sqlalchemy.types import DateTime, Nullable, String, UInt64, UInt8

from models.base import AutoIDMixin, Base


class AdminSession(AutoIDMixin, Base):
    __tablename__ = "admin_session"

    admin_id = Column(String)
    # refresh token stores only the sha256 hash; the plaintext exists only on the client
    refresh_token_hash = Column(String)
    revoked = Column(UInt8, default=0)  # 1=logged out/rotated
    ip = Column(Nullable(String))
    user_agent = Column(Nullable(String))
    created_at = Column(DateTime, default=datetime.now)
    expires_at = Column(DateTime)  # refresh token expiry time
    refreshed_at = Column(Nullable(DateTime))
    version = Column(UInt64, default=0)

    __table_args__ = (
        ReplacingMergeTree(version="version", order_by=["id"]),
        {"implicit_returning": False},
    )
