# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Log parser: splits incremental content into individual log lines per the rule, and parses the log time."""

import re
from datetime import datetime

from core.date_format_map import build_pattern, effective_formats
from models.rule_engine import RuleEngine


def split_stream(text: str, split_pattern: str | None) -> tuple[list[str], str]:
    """Streaming split: returns (complete entry list, trailing incomplete fragment).

    Content between separators is a complete entry; content after the last separator may be
    truncated by the chunk boundary and is returned as the tail, which the caller prepends to the start of the next chunk for re-splitting.
    If there is no separator at all in the text, the whole thing is returned as the tail.

    Normalize CRLF to LF before splitting: a split regex the user wrote with `\\n` (e.g. `^----+\\n`)
    does not match `\\r\\n` on Windows logs, and `\\r` residue remains in entries.
    Normalize after assembling tail + new chunk, so it also merges correctly when the chunk boundary splits exactly between `\\r` and `\\n`.
    """
    if not text:
        return [], ""

    text = text.replace("\r\n", "\n")

    if split_pattern:
        try:
            parts = re.split(split_pattern, text)
        except re.error:
            parts = text.split("\n")
    else:
        parts = text.split("\n")

    if len(parts) <= 1:
        return [], text
    return [p.strip() for p in parts[:-1] if p and p.strip()], parts[-1]


def _parse_with_formats(value: str, formats: list[str]) -> datetime | None:
    """Try each format in the given order; returns None if all fail.

    Date styles may be mixed within the same log (`2026-06-07 15:00:00` and
    `2026-06-07T15:00:00`), and a single strptime format cannot cover them.

    A timezone-bearing format (`%z`) parses to an aware datetime, but the ClickHouse
    DateTime column does not accept tzinfo; strip it here uniformly (keep the wall-clock time, no conversion) —
    alerts and queries both use the original text's time, and conversion would deviate from the log display.
    """
    for fmt in formats:
        ts = _try_strptime(value, fmt.strip())
        if ts is not None:
            return ts
    return None


# Millisecond tail: when the format lacks %f, the regex still swallows `.123` / `,123`, which must be stripped before parsing
_FRACTION_TAIL = re.compile(r"([.,]\d{1,9})$")
_TZ_TAIL = re.compile(r"(?:\s*(?:Z|[+-]\d{2}:?\d{2}))$")


def _try_strptime(value: str, fmt: str) -> datetime | None:
    """Parse with a single format; returns None on failure.

    The regex is more lenient than strptime (it automatically swallows milliseconds/timezones); here we do the opposite:
    keep only what the format itself needs, strip any extra tail, then try.

    - Format lacks %f: the `.123` / `,123` after seconds is not part of it; strip it
    - Format lacks %z: the trailing timezone is not part of it; strip it
    - Format has %f: do not strip milliseconds (even 9-digit microseconds go to %f), but still strip the timezone as needed
    Order matters: strip the timezone first, then handle milliseconds; otherwise `...00.5+0800`
    reduces to `...00.5` and is misjudged as fractional seconds already handled.
    """
    has_fraction = "%f" in fmt
    has_tz = "%z" in fmt

    candidates = [value]
    no_tz = _TZ_TAIL.sub("", value)
    candidates.append(no_tz)
    if not has_fraction:
        candidates.append(_FRACTION_TAIL.sub("", value))
        candidates.append(_FRACTION_TAIL.sub("", no_tz))

    for candidate in candidates:
        try:
            ts = datetime.strptime(candidate, fmt)
        except ValueError:
            continue
        if ts.tzinfo is not None:
            ts = ts.replace(tzinfo=None)
        return _clamp_year(ts)
    return None


def _clamp_year(ts: datetime) -> datetime:
    """When the format has no year, strptime fills in 1900.

    1900 converted to Unix seconds is negative, while ClickHouse DateTime is UInt32;
    writing it raises `'I' format requires 0 <= number <= 4294967295`,
    the whole batch fails to persist and the cursor does not advance — collection loops forever on the same batch.

    Filling in 2000 has two reasons:
    - Far from both ends of the epoch (1970 can still be negative in the early hours of Jan 1 in some timezones,
      and 2106 is already the UInt32 limit);
    - Obviously a "placeholder value", so it is clear at a glance that the log itself carries no year.

    Only changes results that are exactly 1900; users who really wrote %Y are unaffected.
    """
    if ts.year == 1900:
        return ts.replace(year=2000)
    return ts


def parse_timestamp(
    entry: str, rule: RuleEngine, filename: str | None = None
) -> tuple[datetime, str]:
    """Extract the time from the log body; returns (time, content).

    Only the time is recorded: the time is searched out of the body to write the timestamp column, and the body is kept as-is
    (including date fragments like "[ 2024-09-14T10:21:09+08:00 ] "), not removed.
    If no date is matched, fall back to the current time with the body unchanged.

    An empty date_formats on the rule = do not parse the log time; use the collection time directly.
    """
    formats = effective_formats(rule.date_formats_list)
    pattern, _skipped = build_pattern(formats)
    if not pattern:
        return datetime.now(), entry

    try:
        m = re.search(pattern, entry)
    except re.error:
        return datetime.now(), entry
    if not m:
        return datetime.now(), entry

    ts = _parse_with_formats(m.group(1), formats)
    if ts is None:
        return datetime.now(), entry
    return ts, entry
