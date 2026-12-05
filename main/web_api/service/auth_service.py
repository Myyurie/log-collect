# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Authentication business: login session creation, refresh rotation, logout revocation, login log audit, anti-brute-force."""

import uuid
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from core.config import settings
from i18n.catalog import translate
from i18n.context import current_locale

from models.admin import Admin

from web_api.crud.admin_crud import admin_crud
from web_api.crud.admin_log_crud import login_log_crud, record_login
from web_api.crud.session_crud import session_crud
from web_api.schemas.auth import LoginRequest, RefreshRequest
from web_api.schemas.common import ResponseModel
from web_api.service import security
from web_api.utils.errors import AuthError,WebAPIError


def _session_payload(admin: Admin, session_id: str, refresh_token: str) -> dict:
    """Assemble the token data body returned to the client."""
    access_token, expires_in = security.create_access_token(
        admin.id, session_id, admin.token_version or 0
    )
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": expires_in,
        "refresh_expires_in": int(
            (security.refresh_expires_at() - datetime.now()).total_seconds()
        ),
    }


def login(
    db: Session,
    req: LoginRequest,
    *,
    ip: str | None = None,
    user_agent: str | None = None,
) -> ResponseModel:
    """Username-password login: explicit lock check + verify + create session + write login log."""
    admin = admin_crud.get_by_username(db, req.username)
    now = security.now()

    # Explicit lock state: reject if locked_until exists and is not expired, and this attempt extends it.
    # If the attacker keeps trying, the lock keeps being pushed back; only when they stop entirely and locked_until passes does it unlock.
    if admin is not None and admin.locked_until and now < admin.locked_until:
        admin_crud.lock_until(
            db, admin, now + timedelta(minutes=settings.login_lock_minutes)
        )
        record_login(
            db,
            username=req.username,
            admin_id=admin.id,
            success=False,
            ip=ip,
            user_agent=user_agent,
            message=translate("login.locked", current_locale()),
        )
        raise WebAPIError("error.auth.locked")

    # Sliding-window count: only used to trigger the first lock
    lock_since = now - timedelta(minutes=settings.login_lock_minutes)
    failures = login_log_crud.count_recent_failures(db, req.username, lock_since)

    if admin is None or not admin.enabled or not security.verify_password(
        req.password, admin.password_hash or ""
    ):
        record_login(
            db,
            username=req.username,
            admin_id=admin.id if admin is not None else None,
            success=False,
            ip=ip,
            user_agent=user_agent,
            message=translate("login.bad_credentials" if admin else "login.no_account", current_locale()),
        )
        # Threshold reached: write the explicit lock state
        if admin is not None and failures + 1 >= settings.login_fail_threshold:
            admin_crud.lock_until(
                db, admin, now + timedelta(minutes=settings.login_lock_minutes)
            )
            raise WebAPIError("error.auth.bad_credentials")
        raise WebAPIError("error.auth.bad_credentials")

    record_login(
        db,
        username=admin.username,
        admin_id=admin.id,
        success=True,
        ip=ip,
        user_agent=user_agent,
    )
    # Successful login clears any residual expired lock state
    admin = (
        admin_crud.unlock(db, admin) if admin.locked_until else admin
    )
    admin = admin_crud.touch_last_login(db, admin)

    # The session primary key is the JWT's sid; generate the id first so it can be embedded in the refresh token
    session_id = str(uuid.uuid4())
    refresh_token = security.generate_refresh_token(session_id)
    session_crud.create_session(
        db,
        session_id=session_id,
        admin_id=admin.id,
        refresh_token_hash=security.hash_refresh_token(refresh_token),
        expires_at=security.refresh_expires_at(),
        ip=ip,
        user_agent=user_agent,
    )
    return ResponseModel(data=_session_payload(admin, session_id, refresh_token))


def refresh(db: Session, req: RefreshRequest) -> ResponseModel:
    """Exchange a refresh token for a new token pair; the old refresh is immediately invalidated (rotation).

    The refresh token is of the form `<session_id>.<random string>`; query the session row by it, avoiding a full table scan.
    """
    now = datetime.now()
    session_id = security.parse_session_id(req.refresh_token)
    if not session_id:
        raise AuthError("error.auth.refresh_invalid")

    session = session_crud.get_active(db, session_id)
    if session is None or session.revoked or session.expires_at < now:
        raise AuthError("error.auth.refresh_invalid")

    incoming_hash = security.hash_refresh_token(req.refresh_token)
    if not security.constant_time_equals(session.refresh_token_hash, incoming_hash):
        raise AuthError("error.auth.refresh_revoked")

    admin = admin_crud.get(db, session.admin_id)
    if admin is None or not admin.enabled:
        raise AuthError("error.auth.admin_disabled")

    new_refresh = security.generate_refresh_token(session_id)
    session_crud.rotate(db, session, refresh_token_hash=security.hash_refresh_token(new_refresh))
    return ResponseModel(data=_session_payload(admin, session_id, new_refresh))


def logout(db: Session, session_id: str) -> None:
    """Log out the current session: revoke this session (only affects this device)."""
    session = session_crud.get_active(db, session_id)
    if session is None or session.revoked:
        return  # Idempotent: already invalid is treated as logout success
    session_crud.revoke(db, session)


def change_password(db: Session, admin: Admin, old_password: str, new_password: str) -> None:
    """Self-service password change: verify the old password, write the new hash, and immediately invalidate all credentials issued to this account.

    - revoke_all_tokens: token_version +1, invalidating already-issued access tokens immediately;
    - revoke_all_of_admin: revoke all sessions. refresh only verifies session liveness, not
      token_version; without revoking the session, a stolen refresh token could still survive after a password change.

    Note the chained return values: each _insert_new_version expunges the old object and returns a new one;
    passing the old object into the next write operation raises "not present in this Session".
    """
    if not security.verify_password(old_password, admin.password_hash or ""):
        raise WebAPIError("error.admin.wrong_password")
    admin = admin_crud.update(db, admin, {"password_hash": security.hash_password(new_password)})
    admin = admin_crud.revoke_all_tokens(db, admin)
    session_crud.revoke_all_of_admin(db, admin.id)
