# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Alert sender: parses channel config, builds channel instances, completes message dispatch.

Pure dispatch layer: does not touch the database, does not do rate-limit checks; notifier orchestrates persistence.
"""

import json

from core.notify.base import (
    BaseChannel,
    ChannelConfigError,
    NotificationMessage,
    SendResult,
    build_channel,
)
from models.notification_channel import NotificationChannel
from utils.logger import get_logger

logger = get_logger("alert.sender")


def send(channel: NotificationChannel, message: NotificationMessage) -> SendResult:
    """Dispatch a message by channel type. Returns SendResult(ok=False) if config parsing fails or the type is not registered."""
    try:
        config = json.loads(channel.config) if channel.config else {}
        if not isinstance(config, dict):
            raise ChannelConfigError(f"channel config is not a JSON object: {channel.name}")
        impl: BaseChannel = build_channel(channel.type, config)
    except (json.JSONDecodeError, ChannelConfigError, ValueError) as exc:
        logger.error("build channel %s(%s) failed: %s", channel.name, channel.type, exc)
        return SendResult(ok=False, error=str(exc))
    return impl.send(message)
