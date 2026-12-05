# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""First-time setup: when the admin table has no usable super administrator, the deployer creates one self-service.

Unlike the old env seed, the criterion here is no longer "does the table have any row"—
a DB whose super admins were deleted, leaving only viewers, must also be able to re-initialize a super admin,
otherwise the entry point to the management platform would be lost entirely.
"""

from sqlalchemy.orm import Session

from consts.permission_const import ROLE_SUPER
from models.admin import Admin

from web_api.crud.admin_crud import admin_crud
from web_api.schemas.auth import SetupRequest
from web_api.schemas.common import ResponseModel
from web_api.service import security
from web_api.utils.errors import WebAPIError


def _latest_enabled_super(admins: list[Admin]) -> Admin | None:
    for admin in admins:
        if admin.enabled and admin.role == ROLE_SUPER:
            return admin
    return None


def needs_setup(db: Session) -> bool:
    """Whether setup is still needed: no enabled global super exists in the DB."""
    admins, _ = admin_crud.list(db, skip=0, limit=100000)
    return _latest_enabled_super(admins) is None


def setup(db: Session, req: SetupRequest) -> ResponseModel:
    """Create the first super administrator; the email is the account.

    The write path also performs an existence check once: the frontend state check and submission may be raced by concurrent creation,
    so check again here to avoid a second "first" super admin.
    """
    admins, _ = admin_crud.list(db, skip=0, limit=100000)
    if _latest_enabled_super(admins) is not None:
        raise WebAPIError("error.setup.already_initialized")

    username = str(req.email).strip().lower()
    if admin_crud.get_by_username(db, username) is not None:
        raise WebAPIError("error.admin.username_exists")

    admin_crud.create(
        db,
        {
            "username": username,
            "password_hash": security.hash_password(req.password),
            "name": "Admin",
            "email": username,
            "role": ROLE_SUPER,
            "enabled": 1,
        },
    )
    return ResponseModel(message="initialized", data={"username": username})
