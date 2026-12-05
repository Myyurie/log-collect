# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Notification channel abstraction layer: unified message structure, send results, and channel registration mechanism.

To add a channel (e.g. DingTalk, webhook), just:
1. Create a file in this directory implementing a BaseChannel subclass, mark it with @register_channel, and override channel_type;
2. import the module in channel/__init__.py to trigger registration.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class NotificationMessage:
    """Cross-channel unified message payload; each channel decides how to render it."""

    title: str
    content: str
    level: str  # error / warn / info / debug
    project_names: list[str] = field(default_factory=list)
    extra: dict | None = None  # Channel-private extension fields


@dataclass
class SendResult:
    """Unified send result. When ok=False, error carries the reason; channels never throw exceptions internally."""

    ok: bool
    error: str | None = None


class ChannelConfigError(Exception):
    """Channel configuration is missing or invalid."""


class BaseChannel(ABC):
    """Channel base class: all channel implementations inherit from this.

    config is the dict deserialized from notification_channel.config JSON;
    the subclass parses and validates required fields at construction time, raising ChannelConfigError if missing.
    """

    channel_type: str = ""  # Subclasses must override; corresponds to NotificationChannel.type

    def __init__(self, config: dict) -> None:
        self.config = config

    @abstractmethod
    def send(self, message: NotificationMessage) -> SendResult:
        """Synchronously send a notification; any exception must be caught and converted to SendResult(ok=False)."""


# ---------- Registration mechanism ----------

_CHANNEL_REGISTRY: dict[str, type[BaseChannel]] = {}


def register_channel(cls: type[BaseChannel]) -> type[BaseChannel]:
    """Class decorator: registers a channel implementation by channel_type."""
    _CHANNEL_REGISTRY[cls.channel_type] = cls
    return cls


def build_channel(channel_type: str, config: dict) -> BaseChannel:
    """Factory: raises ChannelConfigError when the type is not registered; the caller catches and handles it."""
    cls = _CHANNEL_REGISTRY.get(channel_type)
    if cls is None:
        raise ChannelConfigError(f"unregistered channel type: {channel_type}")
    return cls(config)


def registered_types() -> list[str]:
    """Registered channel types (i.e. those actually able to send at runtime), for the admin platform dropdown."""
    return sorted(_CHANNEL_REGISTRY)
