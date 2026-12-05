# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Administrator business: CRUD, project permission reads/writes, and the sole implementation of permission checks.

See consts/permission_const.py for the permission model. This module provides two sets of capabilities:
- Pure-function checks (project_role_of / is_unrestricted / has_*): reused by api-layer dependencies and each service's read paths
- Visible project set (visible_project_ids / writable_project_ids): read paths narrow by this

Permission exceptions are not raised here: checks are separated from "denial", so read paths can use "filtering" rather than "erroring".
"""

import json

from sqlalchemy.orm import Session

from consts.permission_const import (
    PROJECT_ROLE_NONE,
    PROJECT_ROLE_SUPER,
    PROJECT_ROLE_VIEWER,
    READABLE_PROJECT_ROLES,
    ROLE_SUPER,
    WRITABLE_PROJECT_ROLES,
    default_project_role,
)
from models.admin import Admin

from web_api.crud.admin_crud import admin_crud, parse_project_roles
from web_api.crud.project_crud import project_crud
from web_api.crud.session_crud import session_crud
from web_api.schemas.admin import AdminCreate, AdminUpdate
from web_api.service import security
from web_api.utils.errors import NotFoundError, WebAPIError


def _resolve_role(configured: dict[str, str], global_role: str | None, project_id: str) -> str:
    """Role resolution for a single project.

    A global super always reads/writes all projects, **ignoring per-project config**: the super admin already holds all platform-level
    permissions; allowing per-project demotion would only create the self-contradictory state of "having platform permission but not seeing the project".
    Only a global viewer looks at per-project config: explicit config takes priority; no config means no permission.

    Note that a super's project_roles is lazy data: kept in the DB but not read here;
    if the account is later demoted to viewer, these configs take effect again.
    """
    if global_role == ROLE_SUPER:
        return PROJECT_ROLE_SUPER
    value = configured.get(project_id)
    if value in (PROJECT_ROLE_SUPER, PROJECT_ROLE_VIEWER, PROJECT_ROLE_NONE):
        return value
    return default_project_role(global_role)


def project_role_of(admin: Admin, project_id: str) -> str:
    """Get this administrator's project-level permission under a project.

    A global super is always super (full read/write); a global viewer's explicit config takes priority;
    without config it is derived to none via default_project_role.
    """
    return _resolve_role(parse_project_roles(admin.project_roles), admin.role, project_id)


def is_unrestricted(admin: Admin) -> bool:
    """Whether the user is a global super.

    The semantics go only so far as "the global role is super", used to determine whether platform-level operations are allowed
    (create/delete projects, enable/disable projects, user management).

    A global super can see and write all projects (see _resolve_role), so this check and
    "unrestricted at the project level" are the same thing.
    """
    return admin.role == ROLE_SUPER


def visible_project_ids(db: Session, admin: Admin) -> set[str]:
    """All project ids visible (including read-only) to this administrator, used for read-path filtering.

    A global super hits the short-circuit branch of _resolve_role, each project judged as super,
    so the result is all enabled projects.
    """
    configured = parse_project_roles(admin.project_roles)
    return {
        pid
        for pid in project_crud.all_enabled_ids(db)
        if _resolve_role(configured, admin.role, pid) in READABLE_PROJECT_ROLES
    }


def writable_project_ids(db: Session, admin: Admin) -> set[str]:
    """All project ids writable by this administrator (the frontend uses this to decide button visibility)."""
    configured = parse_project_roles(admin.project_roles)
    return {
        pid
        for pid in project_crud.all_enabled_ids(db)
        if _resolve_role(configured, admin.role, pid) in WRITABLE_PROJECT_ROLES
    }


def can_read_project(admin: Admin, project_id: str) -> bool:
    return project_role_of(admin, project_id) in READABLE_PROJECT_ROLES


def can_write_project(admin: Admin, project_id: str) -> bool:
    return project_role_of(admin, project_id) in WRITABLE_PROJECT_ROLES


def ensure_project_readable(admin: Admin, project_id: str) -> None:
    """Check visibility when reading a single project; raise 404 (not 403) if invisible.

    Deliberately use 404 instead of 403: 403 would leak "this project exists but you lack permission";
    an invisible project should behave identically to "project not found".
    """
    if not can_read_project(admin, project_id):
        raise NotFoundError("error.not_found.project")


def _enabled_super_count(db: Session) -> int:
    """Number of currently enabled global supers, used for the "last super" protection."""
    admins, _ = admin_crud.list(db, skip=0, limit=100000)
    return sum(1 for a in admins if a.enabled and a.role == ROLE_SUPER)


def _is_last_enabled_super(db: Session, admin: Admin) -> bool:
    return (
        admin.enabled == 1
        and admin.role == ROLE_SUPER
        and _enabled_super_count(db) <= 1
    )


def get(db: Session, admin_id: str) -> Admin:
    admin = admin_crud.get(db, admin_id)
    if admin is None:
        raise NotFoundError("error.not_found.admin")
    return admin


def list_admins(db: Session, *, skip: int = 0, limit: int = 20) -> tuple[list[Admin], int]:
    return admin_crud.list(db, skip=skip, limit=limit)


def create(db: Session, req: AdminCreate) -> Admin:
    if admin_crud.get_by_username(db, req.username) is not None:
        raise WebAPIError("error.admin.username_exists")
    data = req.model_dump(exclude={"password", "project_roles"})
    data["password_hash"] = security.hash_password(req.password)
    data["project_roles"] = (
        json.dumps(req.project_roles, ensure_ascii=False) if req.project_roles else None
    )
    return admin_crud.create(db, data)


def update(db: Session, admin_id: str, req: AdminUpdate) -> Admin:
    """PATCH-semantics update. The "last super" protection is applied here, to avoid locking yourself out."""
    admin = get(db, admin_id)
    data = req.model_dump(exclude_unset=True)
    password_changed = "password" in data
    if password_changed:
        data["password_hash"] = security.hash_password(data.pop("password"))
    if "project_roles" in data:
        roles = data.pop("project_roles")
        data["project_roles"] = json.dumps(roles, ensure_ascii=False) if roles else None

    # The last enabled global super may not be demoted or disabled
    demoting = data.get("role") not in (None, ROLE_SUPER)
    disabling = data.get("enabled") is False
    if (demoting or disabling) and _is_last_enabled_super(db, admin):
        raise WebAPIError("error.project.last_super_demote")

    admin = admin_crud.update(db, admin, data)

    # After a password change / disable, credentials already issued to this account must be invalidated immediately:
    # access token relies on token_version increment as fallback; refresh only verifies session liveness and not
    # token_version, so sessions must be revoked as well; otherwise old refresh tokens can still mint new access tokens.
    if password_changed or disabling:
        admin = admin_crud.revoke_all_tokens(db, admin)
        session_crud.revoke_all_of_admin(db, admin.id)

    return admin


def delete(db: Session, admin_id: str) -> None:
    admin = get(db, admin_id)
    if _is_last_enabled_super(db, admin):
        raise WebAPIError("error.project.last_super_protected")
    if not admin_crud.delete(db, admin_id):
        raise NotFoundError("error.not_found.admin")


def admin_out(admin: Admin) -> dict:
    """ORM -> output dict (project_roles deserialized into objects)."""
    return {
        "id": admin.id,
        "username": admin.username,
        "name": admin.name,
        "email": admin.email,
        "role": admin.role,
        "project_roles": parse_project_roles(admin.project_roles),
        "enabled": admin.enabled,
        "created_at": admin.created_at,
        "last_login_at": admin.last_login_at,
    }
