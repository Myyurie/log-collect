# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Project business: CRUD. Delete is soft delete (flip enabled), the row is retained.

Project and rule engine are 1:1: both writing and reading of the rule hang on here; there is no independent rule endpoint.
Deleting a project cascades soft delete of its rules and classifications.
"""

from sqlalchemy.orm import Session

from models.admin import Admin
from models.project import Project

from web_api.crud.project_container_crud import project_container_crud
from web_api.crud.project_crud import project_crud
from web_api.schemas.project import ProjectCreate, ProjectUpdate
from web_api.service import (
    admin_service,
    classification_service,
    compose_sync,
    project_stats_service,
    rule_engine_service,
)
from web_api.utils.errors import NotFoundError, WebAPIError
from utils.logger import get_logger

logger = get_logger("project_service")


def _sync_compose_safely(db: Session) -> None:
    """Rewrite the compose collection mounts. Failure only logs, without affecting project CRUD itself."""
    try:
        compose_sync.sync_compose(project_crud.list_enabled_for_compose(db))
    except Exception as exc:  # noqa: BLE001 deployment sync failure should not block business
        logger.exception("compose sync failed: %s", exc)


def get(db: Session, project_id: str) -> Project:
    project = project_crud.get(db, project_id)
    if project is None:
        raise NotFoundError("error.not_found.project")
    return project


def get_out(db: Session, project_id: str) -> dict:
    """Project detail output, inlining the project's rule engine."""
    project = get(db, project_id)
    return to_out(db, project)


def to_out(db: Session, project: Project) -> dict:
    source_type = project.source_type or "file"
    data = {
        "id": project.id,
        "name": project.name,
        "source_type": source_type,
        "root_path": project.root_path,
        "description": project.description,
        "enabled": project.enabled,
        "init_load": project.init_load,
        "init_load_max": project.init_load_max or 0,
        "created_at": project.created_at,
        "updated_at": project.updated_at,
        "rule_engine": (
            rule_engine_service.get_out_by_project(db, project.id)
            if source_type == "file"
            else None
        ),
        "container": (
            _container_out(db, project.id) if source_type == "container" else None
        ),
    }
    return data


def _container_out(db: Session, project_id: str) -> dict | None:
    entry = project_container_crud.get_by_project(db, project_id)
    if entry is None or not entry.enabled:
        return None
    return {
        "id": entry.id,
        "project_id": entry.project_id,
        "container_name": entry.container_name,
        "stdout_level": entry.stdout_level,
        "stderr_level": entry.stderr_level,
        "last_ns": entry.last_ns or 0,
        "enabled": entry.enabled,
    }


def _sync_container(db: Session, project_id: str, payload, init_load_max: int) -> None:
    """Sync the container registration (container-type projects only). payload being None means no change."""
    if payload is None:
        return
    existing = project_container_crud.get_by_project(db, project_id)
    data = {
        "project_id": project_id,
        "container_name": payload.container_name,
        "stdout_level": payload.stdout_level,
        "stderr_level": payload.stderr_level,
        # Switching containers starts from zero: the old nanosecond cursor belongs to another container and must be cleared
        "init_tail": init_load_max,
        "enabled": 1,
    }
    if existing is None:
        project_container_crud.create(db, data)
        return
    if existing.container_name != payload.container_name:
        data["last_ns"] = 0
    project_container_crud.update(db, existing, data)


def list_projects(
    db: Session,
    admin: Admin,
    *,
    skip: int = 0,
    limit: int = 20,
    keyword: str | None = None,
    enabled: bool | None = None,
) -> tuple[list[dict], int]:
    """By default only list undeleted (enabled=1) projects; only filter by enabled when it is explicitly passed.

    Then narrow to the projects visible to the current administrator: a project with none permission is equivalent to nonexistent for this user.
    The filtering is pushed down to the DB side (`id IN (...)`), so both pagination and total are correct.
    """
    projects, total = project_crud.list(
        db,
        skip=skip,
        limit=limit,
        keyword=keyword,
        enabled=enabled,
        id=admin_service.visible_project_ids(db, admin),
    )
    items = [to_out(db, p) for p in projects]
    # Stats computed in batch for the current page, avoiding per-project DB queries
    counts, latest = project_stats_service.monitored_counts(db, projects)
    for item in items:
        item["file_count"] = counts.get(item["id"], 0)
        item["last_active_at"] = latest.get(item["id"])
    return items, total


def list_options(db: Session, admin: Admin) -> list[dict]:
    """Project dropdown options: only the id/name of undeleted projects visible to the current administrator.

    Permission filtering is mandatory here: dropdown options are the project source for pages such as log query, classification, and notification config;
    without filtering, a viewer could see the ids and names of projects they have no right to in the dropdown.
    """
    projects, _ = project_crud.list(
        db,
        enabled=1,
        skip=0,
        limit=10000,
        id=admin_service.visible_project_ids(db, admin),
    )
    return [{"id": p.id, "name": p.name} for p in projects]


def list_all_options(db: Session) -> list[dict]:
    """id/name of all undeleted projects, **no permission filtering**.

    Only for the project permission matrix in user management: the entry point for configuring permissions is itself restricted to global super,
    and this scenario must see all projects—otherwise a project a super set to none for themselves
    would disappear from the dropdown and could never be granted to others again.
    """
    return [{"id": p.id, "name": p.name} for p in project_crud.list(db, enabled=1, skip=0, limit=10000)[0]]


def create(db: Session, req: ProjectCreate) -> dict:
    # The bool -> 0/1 conversion for UInt8 columns is handled uniformly inside project_crud
    data = req.model_dump(exclude={"rule_engine", "container"})
    if req.source_type == "file":
        data["init_load_max"] = 0
    else:
        # ClickHouse's String column does not accept NULL; use an empty string as a placeholder for the container type
        data["root_path"] = ""
    project = project_crud.create(db, data)
    if req.source_type == "file":
        rule_engine_service.sync(db, project.id, req.rule_engine)
    else:
        _sync_container(db, project.id, req.container, req.init_load_max)
    _sync_compose_safely(db)
    return to_out(db, project)


def update(db: Session, project_id: str, req: ProjectUpdate) -> dict:
    project = get(db, project_id)
    source_type = project.source_type or "file"
    data = req.model_dump(exclude_unset=True, exclude={"rule_engine", "container", "source_type"})

    # The type cannot be changed: collection cursors and rule semantics are completely different
    if req.source_type is not None and req.source_type != source_type:
        raise WebAPIError("error.project.type_immutable")

    if source_type == "file":
        if req.container is not None:
            raise WebAPIError("error.project.file_no_container")
        data.pop("init_load_max", None)
    else:
        if "root_path" in data:
            raise WebAPIError("error.project.container_no_root_path")
        if req.rule_engine is not None:
            raise WebAPIError("error.project.container_no_rule_engine")

    project = project_crud.update(db, project, data)

    if source_type == "file":
        # When rule_engine is not sent, exclude_unset already removes it, but the model default fills it back in,
        # so use model_fields_set to determine whether the frontend actually sent that field
        payload = req.rule_engine if "rule_engine" in req.model_fields_set else None
        rule_engine_service.sync(db, project_id, payload)
    else:
        init_load_max = data.get("init_load_max", project.init_load_max or 0)
        _sync_container(db, project_id, req.container, init_load_max)

    _sync_compose_safely(db)
    # The rule may have changed; the filtered file count cache must be invalidated, otherwise the list still shows the old number
    project_stats_service.invalidate_project_stats(project_id)
    return to_out(db, project)


def remove(db: Session, project_id: str) -> dict:
    """Soft delete: only set enabled to 0; the row is retained and can be restored; rules, classifications, and container registration are soft deleted together."""
    project = get(db, project_id)
    project = project_crud.set_enabled(db, project, False)
    rule_engine_service.remove(db, project_id)
    classification_service.remove_by_project(db, project_id)
    entry = project_container_crud.get_by_project(db, project_id)
    if entry is not None and entry.enabled:
        project_container_crud.set_enabled(db, entry, False)
    _sync_compose_safely(db)
    return to_out(db, project)
