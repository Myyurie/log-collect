# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Rule engine business: project and rule are 1:1; the rule is created/updated/deleted together with the project.

Externally accessed only through project_service; there is no independent rule endpoint.
"""

import json

from sqlalchemy.orm import Session

from models.rule_engine import RuleEngine

from web_api.crud.rule_engine_crud import rule_engine_crud
from web_api.schemas.rule_engine import RuleEnginePayload


def to_out(rule: RuleEngine) -> dict:
    """ORM -> output dict, date_formats deserialized."""
    data = {
        column: getattr(rule, column)
        for column in (
            "id",
            "project_id",
            "name",
            "filename_pattern",
            "split_pattern",
            "smart_date_enabled",
            "path_date_format",
            "timezone",
            "default_level",
            "priority",
            "enabled",
            "created_at",
            "updated_at",
        )
    }
    data["date_formats"] = rule.date_formats_list
    return data


def get_by_project(db: Session, project_id: str) -> RuleEngine | None:
    return rule_engine_crud.get_by_project(db, project_id)


def get_out_by_project(db: Session, project_id: str) -> dict | None:
    """The rule inlined in the project output; enabled=0 (cleared) is treated as no rule."""
    rule = rule_engine_crud.get_by_project(db, project_id)
    if rule is None or not rule.enabled:
        return None
    return to_out(rule)


def _payload_data(project_id: str, payload: RuleEnginePayload) -> dict:
    data = payload.model_dump()
    data["project_id"] = project_id
    # Serialize the list to a JSON string before storing (the ClickHouse column is String); store an empty list as NULL
    data["date_formats"] = json.dumps(
        payload.date_formats, ensure_ascii=False
    ) if payload.date_formats else None
    return data


def sync(db: Session, project_id: str, payload: RuleEnginePayload | None) -> None:
    """Sync the rule according to the rule_engine submitted with the project.

    - payload is None (field not sent): leave as-is
    - payload is empty ({}): soft delete the existing rule; do nothing if none exists
    - payload has content: overwrite if a rule exists (including reviving a soft-deleted one), create if none
    """
    existing = rule_engine_crud.get_by_project(db, project_id)

    if payload is None:
        return

    if not payload.model_fields_set:
        if existing is not None and existing.enabled:
            rule_engine_crud.set_enabled(db, existing, False)
        return

    data = _payload_data(project_id, payload)
    if existing is None:
        rule_engine_crud.create(db, data)
        return
    # Revive the soft-deleted row, avoiding accumulating multiple rules for the same project
    rule_engine_crud.update(db, existing, {**data, "enabled": 1})


def remove(db: Session, project_id: str) -> None:
    """Soft delete its rule as well when the project is deleted."""
    existing = rule_engine_crud.get_by_project(db, project_id)
    if existing is not None and existing.enabled:
        rule_engine_crud.set_enabled(db, existing, False)
