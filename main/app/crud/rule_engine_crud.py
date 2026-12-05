# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Rule engine CRUD: match parsing rules by filename.

rule_engine is a ReplacingMergeTree; the same id may have multiple unmerged version rows.
Reads must take the latest version row by id before checking enabled, otherwise a soft-deleted/changed rule
appears in results in its old version (the same pitfall as the project table).
"""

import re

from sqlalchemy.orm import Session

from models.rule_engine import RuleEngine


def _latest(db: Session, project_id: str) -> list[RuleEngine]:
    """Get the latest version row for each rule id in the project."""
    rows = (
        db.query(RuleEngine)
        .filter(RuleEngine.project_id == project_id)
        .order_by(RuleEngine.id, RuleEngine.version.desc())
        .all()
    )
    latest: dict[str, RuleEngine] = {}
    for row in rows:
        latest.setdefault(row.id, row)
    return list(latest.values())


def list_enabled(db: Session, project_id: str) -> list[RuleEngine]:
    """Enabled rules (judged by the latest version row)."""
    return [r for r in _latest(db, project_id) if r.enabled]


def compile_patterns(rules: list[RuleEngine]) -> list[tuple[re.Pattern, RuleEngine]]:
    """Precompile each rule's filename_pattern for batch matching during the scan phase.

    The scan traverses hundreds of thousands of files; calling re.search(pattern) each time recompiles
    repeatedly, so compiling once and reusing saves a lot of overhead. Invalid regexes are skipped.

    An empty filename_pattern means "match all files" (marked optional in the frontend),
    compiled to `.*` rather than skipped — skipping would invalidate the whole rule and no file would be registered during the scan.
    """
    compiled = []
    for rule in rules:
        pattern = (rule.filename_pattern or "").strip()
        try:
            compiled.append((re.compile(pattern or ".*"), rule))
        except re.error:
            continue
    return compiled


def matches_any(compiled: list[tuple[re.Pattern, RuleEngine]], filename: str) -> bool:
    """Whether the filename matches any rule (coarse filter during the scan phase; priority is irrelevant)."""
    return any(pattern.search(filename) for pattern, _ in compiled)


def match_by_filename(
    db: Session, project_id: str, filename: str
) -> RuleEngine | None:
    """Match rules by filename; when multiple match, take the one with the highest priority.

    An empty filename_pattern matches all files (consistent with compile_patterns).
    """
    best: RuleEngine | None = None
    best_priority: int | None = None

    for rule in list_enabled(db, project_id):
        pattern = (rule.filename_pattern or "").strip()
        try:
            if pattern and not re.search(pattern, filename):
                continue
        except re.error:
            continue

        priority = rule.priority or 0
        if best_priority is None or priority > best_priority:
            best = rule
            best_priority = priority

    return best
