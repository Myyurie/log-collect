# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Notification channel CRUD."""

from sqlalchemy.orm import Session

from models.notification_channel import NotificationChannel


def get_enabled(db: Session, channel_id: str) -> NotificationChannel | None:
    """Get the latest version row of an enabled channel."""
    return (
        db.query(NotificationChannel)
        .filter(
            NotificationChannel.id == channel_id,
            NotificationChannel.enabled == 1,
        )
        .order_by(NotificationChannel.version.desc())
        .first()
    )
