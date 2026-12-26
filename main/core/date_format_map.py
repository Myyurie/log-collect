# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Bidirectional mapping between strptime formats and extraction regexes.

The frontend lets users multi-select "date formats"; the regex is derived automatically from the format,
no longer written by hand.
This is the single implementation of the derivation; log parsing on the collector side and the frontend
example preview must stay consistent with it.

Design trade-offs
-----------------
- Generate the regex strictly from the format: whatever the user has seen is what can be matched; no guessing.
  `%Y-%m-%d %H:%M:%S` only recognizes `2026-06-07 15:00:00` (space-separated);
  to also accept `T` separation, additionally check `%Y-%m-%dT%H:%M:%S`. Multi-select is the union.
- `%m` / `%d` allow one extra digit (`2026-6-7` and `2026-06-07` are both common), and also allow a
  separator right after two digits.
- Strict matching, nothing optional: if `%z` is in the format it must be present, otherwise the format
  doesn't match.
- The output always has exactly 1 capture group; the match span may be wrapped in one layer of paired
  brackets (`[ts]` / `(ts)` / `<ts>`), added uniformly by build_pattern, so that stripping the timestamp
  leaves no stray bracket in the body.
- Timezone `%z` accepts four forms: `+08:00` / `+0800` / `+08` / `Z`.
- Unknown directives (e.g. `%j`) are considered unsupported: that format is excluded from derivation,
  and the frontend shows a hint.
"""

import re
from datetime import datetime

# Regex fragments for each directive. Directives with options are combined as needed below.
_DIRECTIVES: dict[str, str] = {
    "%Y": r"\d{4}",
    "%y": r"\d{2}",
    # Month/day: prefer two digits so that `15:00` isn't swallowed as a "day"
    "%m": r"(?:0[1-9]|1[0-2]|[1-9])",
    "%d": r"(?:0[1-9]|[12]\d|3[01]|[1-9])",
    "%H": r"\d{2}",
    "%I": r"\d{2}",
    "%M": r"\d{2}",
    "%S": r"\d{2}",
    "%f": r"\d{1,9}",
    "%p": r"[AaPp][Mm]",
    "%b": r"[A-Za-z]{3}",
    "%B": r"[A-Za-z]+",
    "%a": r"[A-Za-z]{3}",
    "%A": r"[A-Za-z]+",
    "%z": r"(?:Z|[+-]\d{2}:?\d{2}|[+-]\d{2})",
    "%j": r"\d{1,3}",
}

# System default formats: shown in the frontend dropdown + all enabled when a rule's date_formats are empty (equivalent to selecting all).
# The order is the recommended order.
COMMON_FORMATS: list[str] = [
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
    "%Y/%m/%d %H:%M:%S",
    "%Y-%m-%d %H:%M:%S.%f",
]

# Example formats for the explanation section: a fixed demo moment + a small set of formats covering all supported directives.
# Not reusing COMMON_FORMATS — that's the dropdown candidate list, which only lists the 4 common ones and can't cover
# directives like %b %B %a %A %I %p %j; the explanation section needs "every directive to have a source".
DEMO_MOMENT = datetime(2016, 6, 22, 23, 25, 26, 123000)
DEMO_FORMATS: list[str] = [
    # A form with milliseconds already covers the case without milliseconds (the .%f after seconds is optional when matching),
    # so `%Y-%m-%d %H:%M:%S` is not listed separately.
    "%Y-%m-%d %H:%M:%S.%f",    # %Y %m %d %H %M %S %f
    "%y/%m/%d %I:%M:%S %p",    # %y %I %p
    "%d/%b/%Y:%H:%M:%S %z",    # %b %z
    "%a, %d %B %Y",            # %a %B
    "%A",                      # %A
    "%Y %j",                   # %j (day of year; only readable together with the year)
]

_TOKEN_RE = re.compile(r"%[A-Za-z]|.")

# Whitespace in the format -> one or more spaces/tabs (no newlines, to avoid matching across lines)
_WS = r"[ 	]+"


def unsupported_directives(fmt: str) -> list[str]:
    """Unsupported directives in the format; non-empty means the format's regex cannot be derived."""
    return [t for t in _TOKEN_RE.findall(fmt) if t.startswith("%") and t not in _DIRECTIVES]


_DATE_DIRECTIVES = ("%Y", "%y", "%m", "%d", "%b", "%B", "%a", "%A", "%j")


def has_date_directive(fmt: str) -> bool:
    """Whether the format carries any calendar-date directive (as opposed to time-only)."""
    return any(d in fmt for d in _DATE_DIRECTIVES)


def format_to_regex(fmt: str) -> str:
    """Single strptime format -> extraction regex with 1 capture group.

    Raises ValueError when unsupported; the caller skips that format.
    """
    fmt = (fmt or "").strip()
    if not fmt:
        raise ValueError("empty format")

    missing = unsupported_directives(fmt)
    if missing:
        raise ValueError(f"unsupported directives: {', '.join(missing)}")

    # When milliseconds aren't in the format, automatically swallow a possible .123 / ,123 after the seconds (kept out of the body).
    # ClickHouse DateTime is second-precision only; keeping milliseconds would just pollute the body.
    has_fraction = "%f" in fmt

    # For formats without %z, automatically swallow a possible trailing timezone (+08:00 / +0800 / Z), kept out of the body.
    # Only append it when the format ends with the time: something like `%d/%b/%Y:%H:%M:%S` has no timezone position after it,
    # and forcing a tail would swallow the `+0800` after `:26` into the match, stretching the date fragment.
    ends_with_time = bool(fmt) and fmt.strip()[-2:] in ("%S", "%f")
    tz_tail = (
        "" if ("%z" in fmt or not ends_with_time)
        else r"(?:\s*(?:Z|[+-]\d{2}:?\d{2}))?"
    )
    out: list[str] = []
    seen: set[str] = set()
    for token in _TOKEN_RE.findall(fmt):
        if token.startswith("%"):
            if token in seen:
                raise ValueError(f"duplicate directive: {token}")
            seen.add(token)
            if token == "%S" and not has_fraction:
                out.append(r"\d{2}(?:[.,]\d{1,9})?")
            else:
                out.append(_DIRECTIVES[token])
        elif token.isspace():
            # Whitespace matches "one or more spaces/tabs".
            # syslog pads single-digit days with spaces (`Nov  4`), which a single-space regex can't match.
            if out and out[-1] == _WS:
                continue
            out.append(_WS)
        else:
            out.append(re.escape(token))

    return "(" + "".join(out) + tz_tail + ")"


def effective_formats(formats: list[str] | None) -> list[str]:
    """Stored value -> the list of formats actually in effect.

    Empty list = don't parse the log timestamp, use the collection time (now at write time) instead.
    This is consistent with the frontend description: leaving date formats empty means "don't extract the time".
    """
    return list(formats) if formats else []


def build_pattern(formats: list[str]) -> tuple[str | None, list[str]]:
    """Multiple formats -> a single extraction regex (branches joined with |, keeping 1 capture group).

    Returns (regex, list of skipped formats). If none are usable, the regex is None.
    """
    branches: list[str] = []
    skipped: list[str] = []
    for fmt in formats:
        try:
            regex = format_to_regex(fmt)
        except ValueError:
            skipped.append(fmt)
            continue
        # format_to_regex already has a capture group; unwrap the inner fragment and let the outer layer wrap it uniformly
        branches.append(regex[1:-1])

    if not branches:
        return None, skipped
    # Put longer ones first: prevents `%Y-%m-%d %H:%M:%S` from matching ahead of the millisecond form and losing precision
    branches.sort(key=len, reverse=True)
    core = branches[0] if len(branches) == 1 else "|".join(f"(?:{b})" for b in branches)
    # The outer layer optionally consumes adjacent paired brackets, so no `[]` / `()` / `<>` is left in the body after stripping the timestamp
    wrapped = (
        r"(?:\[\s*|\(\s*|<\s*)?"
        "(" + core + ")"
        r"(?:\s*\]|\s*\)|\s*>)?"
    )
    return wrapped, skipped


def format_example(fmt: str, at: datetime | None = None) -> str:
    """Render a format example at the given moment, for frontend display (the example uses the current time by default).

    For formats containing %z, add a +0800 timezone to the demo moment; otherwise strftime renders an empty
    string and only a lone space is left on the UI.
    """
    moment = at or datetime.now()
    if "%z" in fmt and moment.tzinfo is None:
        from datetime import timedelta, timezone

        moment = moment.replace(tzinfo=timezone(timedelta(hours=8)))
    try:
        return moment.strftime(fmt)
    except (ValueError, TypeError):
        return ""
