# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""System config read/write.

Single-row table (fixed primary key); changes insert a new version row, reads take the latest by version.
Currently only carries "log retention period".
"""

from datetime import datetime

from sqlalchemy.orm import Session

from models.system_config import SYSTEM_CONFIG_ID, SystemConfig
from utils.common import next_version


class SystemConfigCRUD:
    def get(self, db: Session) -> SystemConfig | None:
        """Fetch the latest-version row (multiple rows may exist when merge lags; take the max by version)."""
        return (
            db.query(SystemConfig)
            .filter(SystemConfig.id == SYSTEM_CONFIG_ID)
            .order_by(SystemConfig.version.desc())
            .limit(1)
            .first()
        )

    def save(self, db: Session, *, log_retention_days: int) -> SystemConfig:
        """Write a new version row (keeping the fixed primary key, version monotonically increasing)."""
        current = self.get(db)
        version = next_version(current.version) if current is not None else next_version(0)
        obj = SystemConfig(
            id=SYSTEM_CONFIG_ID,
            log_retention_days=int(log_retention_days),
            version=version,
            updated_at=datetime.now(),
        )
        if current is not None and current in db:
            db.expunge(current)
        db.add(obj)
        db.commit()
        return obj


system_config_crud = SystemConfigCRUD()
