# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""General utilities: purely generic helpers for time, strings, exception capture, etc."""

import time
from datetime import datetime


def now_str(fmt: str = "%Y-%m-%d %H:%M:%S") -> str:
    """Return the current time as a string."""
    return datetime.now().strftime(fmt)


def next_version(current: int | None) -> int:
    """Value for the ReplacingMergeTree version column: monotonically increasing, never regresses.

    With a plain `current + 1`, two concurrent writes compute the same version,
    and ReplacingMergeTree keeps an arbitrary row when versions are equal, silently dropping one update.
    Uses max of millisecond timestamp and increment: virtually no collisions under concurrency,
    while remaining compatible with existing small integer versions.
    """
    return max((current or 0) + 1, int(time.time() * 1000))

