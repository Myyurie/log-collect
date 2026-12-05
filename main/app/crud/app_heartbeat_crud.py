# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Collector heartbeat read/write.

Write side (app process): worker starts a heartbeat thread that upserts once per interval.
Read side (web_api): takes the latest row and compares against the timeout to decide whether the collector process is alive.

The timeout definition lives in consts/heartbeat_const.py and is shared by both sides.
"""

from datetime import datetime

from sqlalchemy.orm import Session

from consts.heartbeat_const import HEARTBEAT_ID, PHASE_RUNNING
from models.app_heartbeat import AppHeartbeat


def beat(db: Session, *, phase: str = PHASE_RUNNING, latency_ms: int = 0) -> None:
    """Write one heartbeat (new version of the same primary key row; ReplacingMergeTree keeps only the latest).

    phase distinguishes "initial scan" from "normal collection"; the web_api home page shows three states based on it.
    latency_ms is the collection latency (milliseconds), used for display on the home page.
    """
    now = datetime.now()
    db.add(
        AppHeartbeat(
            id=HEARTBEAT_ID,
            updated_at=now,
            phase=phase,
            latency_ms=max(0, int(latency_ms)),
            # Millisecond timestamp both guarantees monotonic increase and prevents version from reverting to an old value after a process restart
            version=int(now.timestamp() * 1000),
        )
    )
    db.commit()


def latest(db: Session) -> AppHeartbeat | None:
    """Get the latest heartbeat row. When ReplacingMergeTree has not merged yet there may be multiple rows; take the one with the largest version."""
    return (
        db.query(AppHeartbeat)
        .filter(AppHeartbeat.id == HEARTBEAT_ID)
        .order_by(AppHeartbeat.version.desc())
        .limit(1)
        .first()
    )
