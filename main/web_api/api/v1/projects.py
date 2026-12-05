# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Project management routes.

Permission rules (see consts/permission_const.py):
- List/detail: login is enough, but only projects **visible** to the current administrator are returned (none projects are equivalent to nonexistent)
- Create project / delete (soft delete) / enable-disable (enabled): global super only
- Edit project details and rule: global super, or read-write permission on the project

"Can configure this project's rule classifications but cannot delete this project" lands here:
PATCH's name/root_path/description/rule_engine is open to project super,
while enabled (soft delete/restore) has a separate check that recognizes only global super.
"""

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from core.timezone_options import DEFAULT_TIMEZONE, TIMEZONE_OPTIONS
from utils.sql_logger import enable_sql_logging
from i18n.catalog import translate
from i18n.context import current_locale
from web_api.api.deps import (
    ensure_project_writable,
    get_current_admin,
    get_db,
    log_operation,
    require_unrestricted,
)
from web_api.schemas.common import PageData, ResponseModel
from web_api.schemas.project import (
    ProjectCreate,
    ProjectFileOut,
    ProjectOut,
    ProjectUpdate,
)
from web_api.service import admin_service, project_service, project_stats_service
from web_api.utils.errors import PermissionDeniedError

from consts.level_const import DEFAULT_LEVEL, LEVEL_VALUES

router = APIRouter(prefix="/projects", tags=["Projects"])


# Note: the named routes below must be declared before /{project_id}, otherwise they would be matched as project_id
@router.get("/setOptions", summary="Project config options (timezone, log level, source type, etc.)")
def set_options(_: object = Depends(get_current_admin)) -> ResponseModel:
    return ResponseModel(
        data={
            "timezones": TIMEZONE_OPTIONS,
            "default_timezone": DEFAULT_TIMEZONE,
            # Sorted by ascending severity; the frontend dropdown uses it directly
            "levels": sorted(LEVEL_VALUES, key=LEVEL_VALUES.get),
            "default_level": DEFAULT_LEVEL,
            "source_types": [
                {"value": "file", "label": "Log files"},
                {"value": "container", "label": "Docker containers"},
            ],
        }
    )


@router.get("/getOptions", summary="Project dropdown options (id + name, filtered by permission)")
def get_options(
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    """Return only the id/name of undeleted projects visible to the current administrator, for the project dropdown on other pages."""
    return ResponseModel(data={"projects": project_service.list_options(db, current)})


@router.get("/getAllOptions", summary="All project dropdown options (super only, for user management)")
def get_all_options(
    db: Session = Depends(get_db),
    _: object = Depends(require_unrestricted),
) -> ResponseModel:
    """No permission filtering, for the project permission matrix in user management (reason see project_service.list_all_options)."""
    return ResponseModel(data={"projects": project_service.list_all_options(db)})


@router.get("", summary="Project list (filtered by permission)")
def list_projects(
    skip: int = 0,
    limit: int = Query(default=20, ge=1, le=200),
    keyword: str | None = None,
    enabled: bool | None = True,
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    projects, total = project_service.list_projects(
        db, current, skip=skip, limit=limit, keyword=keyword, enabled=enabled
    )
    items = [ProjectOut.model_validate(p) for p in projects]
    return ResponseModel(
        data=PageData[ProjectOut](items=items, total=total, skip=skip, limit=limit)
    )


@router.get("/dateFormatOptions", summary="Common date format options (with current-time example)")
def date_format_options(
    formats: str | None = None,
    _: object = Depends(get_current_admin),
) -> ResponseModel:
    """Rule engine "date format" options.

    - formats: dropdown candidates, rendered with an example using the current time
    - demos: explanation-area examples, with a fixed demo moment, covering all supported directives
    """
    from datetime import datetime

    from core.date_format_map import (
        COMMON_FORMATS,
        DEMO_FORMATS,
        DEMO_MOMENT,
        format_example,
    )

    now = datetime.now()
    data = {
        "formats": [
            {"format": fmt, "example": format_example(fmt, now)}
            for fmt in COMMON_FORMATS
        ],
        "demos": [
            {"format": fmt, "example": format_example(fmt, DEMO_MOMENT)}
            for fmt in DEMO_FORMATS
        ],
    }
    # Optional: render examples for custom formats. Placed here rather than hardcoded in the frontend,
    # because %b/%B/%a/%A depend on locale, and the frontend JS month names may not match Python.
    if formats:
        data["examples"] = [
            {"format": fmt, "example": format_example(fmt, now)}
            for fmt in [f.strip() for f in formats.split("|") if f.strip()]
        ]
    return ResponseModel(data=data)


@router.get("/{project_id}/files", summary="Project monitored files detail")
def list_project_files(
    project_id: str,
    skip: int = 0,
    limit: int = Query(default=20, ge=1, le=200),
    keyword: str | None = None,
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    """The file list filtered by the current filename rule, supporting pagination and filename search.

    Requires read permission (including read-only viewer); invisible projects are handled as 404, consistent with project detail.
    """
    admin_service.ensure_project_readable(current, project_id)
    project = project_service.get(db, project_id)
    limit = max(1, min(limit, project_stats_service.MAX_PAGE_SIZE))
    items, total = project_stats_service.list_files(
        db, project, skip=max(0, skip), limit=limit, keyword=keyword
    )
    rows = [ProjectFileOut(**f) for f in items]
    return ResponseModel(
        data=PageData[ProjectFileOut](items=rows, total=total, skip=skip, limit=limit)
    )


@router.get("/{project_id}", summary="Project detail")
def get_project(
    project_id: str,
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    admin_service.ensure_project_readable(current, project_id)
    return ResponseModel(data=ProjectOut.model_validate(project_service.get_out(db, project_id)))


@router.post("", status_code=201, summary="Create project (incl. rule engine, global super only)")
def create_project(
    req: ProjectCreate,
    request: Request,
    db: Session = Depends(get_db),
    current=Depends(require_unrestricted),
) -> ResponseModel:
    project = project_service.create(db, req)
    log_operation(db, request, current, target=project["id"], detail=translate("audit.project.create", current_locale(), name=project["name"]))
    return ResponseModel(message="created", data=ProjectOut.model_validate(project))


@router.patch("/{project_id}", summary="Update project (incl. rule engine)")
def update_project(
    project_id: str,
    req: ProjectUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    """Project read-write permission can edit details and rule; enable-disable (enabled) and delete still recognize only global super."""
    ensure_project_writable(current, project_id)
    if "enabled" in req.model_fields_set and not admin_service.is_unrestricted(current):
        raise PermissionDeniedError("error.project.admin_enable_forbidden")
    project = project_service.update(db, project_id, req)
    log_operation(db, request, current, target=project_id, detail=translate("audit.project.update", current_locale(), name=project["name"]))
    return ResponseModel(data=ProjectOut.model_validate(project))


@router.delete("/{project_id}", summary="Delete project (soft delete, global super only)")
def delete_project(
    project_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current=Depends(require_unrestricted),
) -> ResponseModel:
    project_service.remove(db, project_id)
    log_operation(db, request, current, target=project_id, detail=translate("audit.project.delete", current_locale()))
    return ResponseModel(message=translate("ok.deleted", current_locale()))
