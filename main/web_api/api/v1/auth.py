# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Authentication routes: first-time setup, login, refresh, logout."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from i18n.catalog import translate
from i18n.context import current_locale
from web_api.api.deps import (
    get_client_ip,
    get_current_admin,
    get_current_session_id,
    get_db,
)
from web_api.crud.admin_crud import parse_project_roles
from web_api.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    RefreshRequest,
    SetupRequest,
)
from web_api.schemas.common import ResponseModel
from web_api.service import admin_service, auth_service, setup_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.get("/setup-status", summary="Whether first-time super admin setup is needed")
def setup_status(db: Session = Depends(get_db)) -> ResponseModel:
    """No auth: the login page and setup page use this to decide whether to redirect."""
    return ResponseModel(data={"needs_setup": setup_service.needs_setup(db)})


@router.post("/setup", status_code=201, summary="First-time super admin setup (email as account)")
def setup(req: SetupRequest, db: Session = Depends(get_db)) -> ResponseModel:
    """Only usable when there is no enabled super administrator in the DB; on success, go to the login page and log in with that email."""
    return setup_service.setup(db, req)


@router.post("/login", summary="Log in to get tokens")
def login(req: LoginRequest, request: Request, db: Session = Depends(get_db)) -> ResponseModel:
    return auth_service.login(
        db,
        req,
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )


@router.get("/me", summary="Get current admin info and permissions")
def me(admin=Depends(get_current_admin), db: Session = Depends(get_db)) -> ResponseModel:
    """In addition to basic info, return the data needed for permission checks; the frontend uses this to decide button visibility.

    `unrestricted` being true means global super (not subject to project-level restrictions); otherwise the frontend uses
    `writable_project_ids` to decide whether a project is writable. Visibility is not echoed back: the project list endpoint
    is already filtered by visible projects, so the list the frontend receives is itself the visible set.
    """
    unrestricted = admin_service.is_unrestricted(admin)
    return ResponseModel(
        data={
            "id": admin.id,
            "username": admin.username,
            "name": admin.name,
            "email": admin.email,
            "role": admin.role,
            "project_roles": parse_project_roles(admin.project_roles),
            "unrestricted": unrestricted,
            "writable_project_ids": sorted(admin_service.writable_project_ids(db, admin)),
            "last_login_at": admin.last_login_at.strftime("%Y-%m-%d %H:%M:%S")
            if admin.last_login_at
            else None,
        }
    )


@router.post("/refresh", summary="Refresh token (rotate refresh token)")
def refresh(req: RefreshRequest, db: Session = Depends(get_db)) -> ResponseModel:
    return auth_service.refresh(db, req)


@router.post("/change-password", summary="Change current admin password (verify old password)")
def change_password(
    req: ChangePasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    """After a successful password change, token_version +1 invalidates all issued tokens; the frontend must guide the user to log in again."""
    auth_service.change_password(db, current, req.old_password, req.new_password)
    return ResponseModel(message=translate("ok.password_changed", current_locale()))


@router.post("/logout", summary="Log out (revoke current session)")
def logout(
    db: Session = Depends(get_db),
    session_id: str = Depends(get_current_session_id),
) -> ResponseModel:
    """Depends only on sid: logout is idempotent, and an already-invalid session also returns success."""
    auth_service.logout(db, session_id)
    return ResponseModel(message=translate("ok.logged_out", current_locale()))
