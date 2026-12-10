# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Notification channel package: aggregates and registers all implemented channels.

After adding a new channel file, import it here once to trigger registration via @register_channel.
"""

from core.notify import dingtalk, discord  # noqa: F401
from core.notify import email  # noqa: F401
from core.notify import feishu, googlechat, mattermost, msteams, slack, twitch  # noqa: F401
from core.notify import webhook  # noqa: F401
from core.notify import wecom  # noqa: F401
from core.notify.base import (
    BaseChannel,
    ChannelConfigError,
    NotificationMessage,
    SendResult,
    build_channel,
    register_channel,
    registered_types,
)

__all__ = [
    "BaseChannel",
    "ChannelConfigError",
    "NotificationMessage",
    "SendResult",
    "build_channel",
    "register_channel",
    "registered_types",
]
