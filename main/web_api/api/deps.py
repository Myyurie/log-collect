# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Shared dependencies: database session, login authentication, permission checks (global roles + project-level permissions), operation logging.

Authentication reads the database on every request, caching no permission copies in-process:
after an admin's permissions are changed or the admin is disabled, the next request takes effect immediately without waiting for token expiry.
"""

import jwt
from fastapi import Depends, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from core.database import SessionLocal
from models.admin import Admin

from web_api.crud.admin_crud import admin_crud
from web_api.crud.admin_log_crud import record_operation
from web_api.crud.session_crud import session_crud
from web_api.service import admin_service, security
from web_api.utils.errors import AuthError, PermissionDeniedError

# tokenUrl points to the login endpoint, used by the Authorize button in OpenAPI docs
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


def get_db():
    """FastAPI dependency: one database session per request."""
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_client_ip(request: Request) -> str | None:
    """Get client IP: prefer the first address in X-Forwarded-For (reverse proxy scenario)."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


def get_current_session_id(
    token: str = Depends(oauth2_scheme),
) -> str:
    """Only decode the sid from the access token (needed by the logout endpoint; does not verify whether the session is alive)."""
    try:
        payload = security.decode_access_token(token)
    except jwt.PyJWTError as e:
        raise AuthError("error.auth.invalid_token") from e
    session_id = payload.get("sid")
    if not session_id:
        raise AuthError("error.auth.token_invalid")
    return session_id


def get_current_admin(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> Admin:
    """Login authentication: decode token + verify session is alive + verify token_version; returns 401 on failure.

    Verification order:
    1. JWT signature and validity
    2. Scheme B: session not revoked, not expired (supports single-device logout)
    3. Scheme A fallback: token.ver matches admin.token_version (password change/account disable invalidates all)
    4. Admin exists and is enabled
    Permission fields do not come from the token, but from the admin row read below.
    """
    try:
        payload = security.decode_access_token(token)
    except jwt.PyJWTError as e:
        raise AuthError("error.auth.invalid_token") from e

    admin_id = payload.get("sub")
    session_id = payload.get("sid")
    if not admin_id or not session_id:
        raise AuthError("error.auth.token_invalid")

    session = session_crud.get_active(db, session_id)
    if session is None or session.revoked or session.expires_at < security.now():
        raise AuthError("error.auth.session_expired")
    if session.admin_id != admin_id:
        raise AuthError("error.auth.token_session_mismatch")

    admin = admin_crud.get(db, admin_id)
    if admin is None or not admin.enabled:
        raise AuthError("error.auth.admin_disabled")
    if payload.get("ver") != (admin.token_version or 0):
        raise AuthError("error.auth.credentials_stale")
    return admin


def require_roles(*roles: str):
    """Global role check factory. Usage: `Depends(require_roles("super"))`"""

    def checker(admin: Admin = Depends(get_current_admin)) -> Admin:
        if admin.role not in roles:
            raise PermissionDeniedError("error.permission.roles_required", roles=", ".join(roles))
        return admin

    return checker


def require_project_role(*roles: str):
    """Project-level permission check factory: the route must carry a path parameter `project_id`.

    See admin_service.project_role_of for the resolution rules: a global super is always super (per-project config
    does not apply to it); for a global viewer, an explicit config takes priority, and with no config it is none (no permission at all).
    Usage: `Depends(require_project_role("super"))`
    """

    def checker(
        project_id: str,
        admin: Admin = Depends(get_current_admin),
    ) -> Admin:
        role = admin_service.project_role_of(admin, project_id)
        if role not in roles:
            raise PermissionDeniedError(
            "error.permission.project_denied", project_id=project_id, role=role
        )
        return admin

    return checker


def ensure_project_writable(admin: Admin, project_id: str) -> None:
    """Project write permission check: use this when project_id comes from the request body or needs a lookup, not via a dependency factory.

    Used by classification creation (project_id in body), classification add/update/delete (body holds a classification_id,
    so its project_id must first be looked up), and notification configs (bound to multiple projects).
    """
    if not admin_service.can_write_project(admin, project_id):
        raise PermissionDeniedError("error.permission.project_write_denied", project_id=project_id)


def require_unrestricted(admin: Admin = Depends(get_current_admin)) -> Admin:
    """Requires global super: not subject to project-level restrictions. Used for project create/delete/enable-disable and admin management."""
    if not admin_service.is_unrestricted(admin):
        raise PermissionDeniedError("error.permission.super_required")
    return admin


def log_operation(
    db: Session,
    request: Request,
    admin: Admin,
    *,
    target: str | None = None,
    detail: str | None = None,
    success: bool = True,
) -> None:
    """Operation log audit: write-operation routes call this after the business succeeds."""
    record_operation(
        db,
        admin_id=admin.id,
        username=admin.username,
        method=request.method,
        path=request.url.path,
        target=target,
        detail=detail,
        ip=get_client_ip(request),
        success=success,
    )
