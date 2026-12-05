# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Login log and operation log CRUD.

Both tables are plain MergeTree (not ReplacingMergeTree); the base class's FINAL / version-row logic does not apply,
and list queries are built directly with the ORM.
"""

from datetime import datetime

from sqlalchemy.orm import Session

from models.admin_login_log import AdminLoginLog
from models.admin_operation_log import AdminOperationLog

from web_api.crud.base import CRUDBase


class AdminLoginLogCRUD(CRUDBase[AdminLoginLog]):
    def list_by_username(
        self, db: Session, username: str, *, skip: int = 0, limit: int = 20
    ) -> list[AdminLoginLog]:
        return (
            db.query(AdminLoginLog)
            .filter(AdminLoginLog.username == username)
            .order_by(AdminLoginLog.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def list_logs(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 20,
        username: str | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
    ) -> tuple[list[AdminLoginLog], int]:
        """Global login logs: filter by operating user (exact match) and time range, newest first."""
        query = db.query(AdminLoginLog)
        if username:
            query = query.filter(AdminLoginLog.username == username)
        if start_time:
            query = query.filter(AdminLoginLog.created_at >= start_time)
        if end_time:
            query = query.filter(AdminLoginLog.created_at <= end_time)
        total = query.count()
        rows = (
            query.order_by(AdminLoginLog.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
        return rows, total

    def count_recent_failures(self, db: Session, username: str, since: datetime) -> int:
        """Count failures within the time window (basis for anti-brute-force lockout)."""
        return (
            db.query(AdminLoginLog)
            .filter(
                AdminLoginLog.username == username,
                AdminLoginLog.success == 0,
                AdminLoginLog.created_at >= since,
            )
            .count()
        )


class AdminOperationLogCRUD(CRUDBase[AdminOperationLog]):
    def list_by_admin(
        self, db: Session, admin_id: str, *, skip: int = 0, limit: int = 20
    ) -> list[AdminOperationLog]:
        return (
            db.query(AdminOperationLog)
            .filter(AdminOperationLog.admin_id == admin_id)
            .order_by(AdminOperationLog.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def list_logs(
        self,
        db: Session,
        *,
        skip: int = 0,
        limit: int = 20,
        username: str | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
    ) -> tuple[list[AdminOperationLog], int]:
        """Global operation logs: filter by operating user (exact match) and time range, newest first."""
        query = db.query(AdminOperationLog)
        if username:
            query = query.filter(AdminOperationLog.username == username)
        if start_time:
            query = query.filter(AdminOperationLog.created_at >= start_time)
        if end_time:
            query = query.filter(AdminOperationLog.created_at <= end_time)
        total = query.count()
        rows = (
            query.order_by(AdminOperationLog.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )
        return rows, total


login_log_crud = AdminLoginLogCRUD(AdminLoginLog)
operation_log_crud = AdminOperationLogCRUD(AdminOperationLog)


def record_login(
    db: Session,
    *,
    username: str,
    admin_id: str | None,
    success: bool,
    ip: str | None = None,
    user_agent: str | None = None,
    message: str | None = None,
) -> AdminLoginLog:
    """Write a login log entry (on success or failure)."""
    return login_log_crud.create(
        db,
        {
            "username": username,
            "admin_id": admin_id,
            "success": 1 if success else 0,
            "ip": ip,
            "user_agent": user_agent,
            "message": message,
            "created_at": datetime.now(),
        },
    )


def record_operation(
    db: Session,
    *,
    admin_id: str,
    username: str | None = None,
    method: str | None = None,
    path: str | None = None,
    target: str | None = None,
    detail: str | None = None,
    ip: str | None = None,
    success: bool = True,
) -> AdminOperationLog:
    """Write an operation log entry."""
    return operation_log_crud.create(
        db,
        {
            "admin_id": admin_id,
            "username": username,
            "method": method,
            "path": path,
            "target": target,
            "detail": detail,
            "ip": ip,
            "success": 1 if success else 0,
            "created_at": datetime.now(),
        },
    )
