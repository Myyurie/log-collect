# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Administrator CRUD.

The admin table is ReplacingMergeTree; the version column cannot be UPDATEd (see README key conventions);
all changes go through _insert_new_version: keep the original id, version+1, insert a new row with all fields.
"""

import json
from datetime import datetime

from sqlalchemy.orm import Session

from models.admin import Admin
from utils.common import next_version

from web_api.crud.base import CRUDBase


class AdminCRUD(CRUDBase[Admin]):
    def _latest(self, db: Session, **filters) -> Admin | None:
        """Fetch the latest-version row: when multiple versions of the same id are not merged, must take the max by version (see README key convention 3)."""
        return (
            db.query(Admin)
            .filter_by(**filters)
            .order_by(Admin.version.desc())
            .limit(1)
            .first()
        )

    def get(self, db: Session, pk: str) -> Admin | None:
        """Override base class: db.get hits the old-version row, so take the latest by version instead."""
        return self._latest(db, id=pk)

    def get_by_username(self, db: Session, username: str) -> Admin | None:
        return self._latest(db, username=username)

    def _insert_new_version(self, db: Session, obj: Admin, **changes) -> Admin:
        """Insert a new version based on the existing row: id unchanged, version+1, unchanged fields carried over as-is."""
        fields = {
            "id": obj.id,
            "username": obj.username,
            "password_hash": obj.password_hash,
            "name": obj.name,
            "email": obj.email,
            "role": obj.role,
            "project_roles": obj.project_roles,
            "token_version": obj.token_version or 0,
            "enabled": obj.enabled,
            "locked_until": obj.locked_until,
            "created_at": obj.created_at,
            "last_login_at": obj.last_login_at,
            "version": next_version(obj.version),
        }
        fields.update(changes)
        new_obj = Admin(updated_at=datetime.now(), **fields)
        if obj in db:  # An object already expunged by a prior write operation cannot be expunged again
            db.expunge(obj)
        db.add(new_obj)
        db.commit()
        return new_obj

    def update(self, db: Session, obj: Admin, obj_in: dict) -> Admin:
        """Override base class: change to inserting a new version row."""
        return self._insert_new_version(db, obj, **obj_in)

    def touch_last_login(self, db: Session, obj: Admin) -> Admin:
        return self._insert_new_version(db, obj, last_login_at=datetime.now())

    def set_enabled(self, db: Session, obj: Admin, enabled: bool) -> Admin:
        return self._insert_new_version(db, obj, enabled=1 if enabled else 0)

    def set_token_version(self, db: Session, obj: Admin, token_version: int) -> Admin:
        """Scheme A fallback switch: after incrementing, all tokens already issued to this administrator are immediately invalidated."""
        return self._insert_new_version(db, obj, token_version=token_version)

    def revoke_all_tokens(self, db: Session, obj: Admin) -> Admin:
        """Increment token_version: called on password change, account disable, or forced logout."""
        return self.set_token_version(db, obj, (obj.token_version or 0) + 1)

    def lock_until(self, db: Session, obj: Admin, until: datetime) -> Admin:
        """Set the lock expiration time (anti-brute-force)."""
        return self._insert_new_version(db, obj, locked_until=until)

    def unlock(self, db: Session, obj: Admin) -> Admin:
        """Clear the lock (called on successful login, clearing any residual expired locked_until)."""
        return self._insert_new_version(db, obj, locked_until=None)


def parse_project_roles(raw: str | None) -> dict[str, str]:
    """Parse the admin.project_roles JSON field; non-legal values return an empty dict.

    Returned as-is without semantic filtering: if the DB contains an early-written `none`, the caller handles it as
    "equivalent to unconfigured" (the frontend seedOverrides folds it into none, and the decision-side
    _resolve_role result is likewise consistent).
    """
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except (ValueError, TypeError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {str(k): str(v) for k, v in data.items()}


admin_crud = AdminCRUD(Admin)
