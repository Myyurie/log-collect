# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Log classification matching: decides whether a log matches a classification and uses that classification's level if so.

Matching semantics (user-configurable):
- match_pattern (regex) and keywords (keyword list): **fill in at least one**
- Only one filled: judge by the one filled
- Both filled: **both must match** (AND)
- Within keywords: keyword_mode = any (any match) / all (all match)
- When multiple classifications match at once, take the one with the highest priority

Keyword comparison is uniformly lowercased, case-insensitive; regexes are passed to re.search as-is (users may include (?i)).
"""

import re

from consts.level_const import DEFAULT_LEVEL, LEVEL_VALUES
from models.log_classification import LogClassification

MODE_ANY = "any"  # any keyword matches
MODE_ALL = "all"  # all keywords match


def parse_keywords(raw: str | None) -> list[str]:
    """Keyword storage format: newline-separated (the frontend tag input joins with "\n").

    Compatible with the old comma-separated style; trims whitespace, drops empty items, dedupes preserving order.
    """
    if not raw:
        return []
    parts = re.split(r"[,\n\r]", raw)
    seen: set[str] = set()
    result: list[str] = []
    for part in parts:
        item = part.strip()
        if not item:
            continue
        key = item.lower()
        if key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def _regex_hit(pattern: str | None, content: str) -> bool:
    pattern = (pattern or "").strip()
    if not pattern:
        return False
    try:
        return bool(re.search(pattern, content))
    except re.error:
        # Invalid regex: the whole classification does not match, avoiding silently matching everything
        return False


def _keywords_hit(keywords: list[str], mode: str, content: str) -> bool:
    if not keywords:
        return False
    lowered = content.lower()
    hits = [k.lower() in lowered for k in keywords]
    if mode == MODE_ALL:
        return all(hits)
    return any(hits)


def matches(cls: LogClassification, content: str) -> bool:
    """Whether a single classification matches. Never matches when both conditions are empty."""
    has_regex = bool((cls.match_pattern or "").strip())
    keywords = parse_keywords(cls.keywords)
    has_keywords = bool(keywords)

    if not has_regex and not has_keywords:
        return False

    regex_ok = _regex_hit(cls.match_pattern, content) if has_regex else True
    if not regex_ok:
        return False
    if not has_keywords:
        return True

    mode = (cls.keyword_mode or MODE_ANY).strip().lower()
    return _keywords_hit(keywords, mode, content)


def match(
    classifications: list[LogClassification], content: str
) -> tuple[LogClassification | None, str, int]:
    """Match the classification the log content belongs to; when multiple match, take the highest priority.

    classifications is preloaded by the caller (e.g. once per file) to avoid querying per entry.
    Returns (classification, level, level_value). On no match, classification is None and
    level uses the default level passed in by the caller.
    """
    best: LogClassification | None = None
    best_priority: int | None = None

    for cls in classifications:
        if not matches(cls, content):
            continue
        priority = cls.priority or 0
        if best_priority is None or priority > best_priority:
            best = cls
            best_priority = priority

    if best is not None:
        return best, (best.level or DEFAULT_LEVEL), (
            best.level_value or LEVEL_VALUES[DEFAULT_LEVEL]
        )

    return None, DEFAULT_LEVEL, LEVEL_VALUES[DEFAULT_LEVEL]


def level_value_for(level: str) -> int:
    """Level name -> value; unknown levels fall back to info."""
    return LEVEL_VALUES.get((level or "").lower(), LEVEL_VALUES[DEFAULT_LEVEL])
