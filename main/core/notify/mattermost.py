# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Mattermost notification channel: Incoming Webhook.

config JSON convention:
{
  "webhook": "https://mattermost.example.com/hooks/xxxx",
  "channel": "town-square",   // optional, overrides the default channel
  "username": "LogSentry",    // optional
  "timeout": 30
}

Success returns HTTP 200 + the plain text `ok`.
"""

from core.notify.base import (
    ChannelConfigError,
    NotificationMessage,
    register_channel,
)
from core.notify.webhook_base import WebhookChannel, text_of


@register_channel
class MattermostChannel(WebhookChannel):
    channel_type = "mattermost"

    def __init__(self, config: dict) -> None:
        super().__init__(config)
        webhook = (config.get("webhook") or "").strip()
        if not webhook:
            raise ChannelConfigError("mattermost channel missing webhook")
        self.webhook = webhook
        self.channel = (config.get("channel") or "").strip()
        self.username = (config.get("username") or "").strip()

    def build_payload(self, message: NotificationMessage) -> dict:
        payload: dict = {"text": text_of(message)}
        if self.channel:
            payload["channel"] = self.channel
        if self.username:
            payload["username"] = self.username
        return payload

    def check_response(self, status: int, body: str) -> str | None:
        if status != 200:
            return f"HTTP {status}: {body[:300]}"
        if body.strip() != "ok":
            return body[:300]
        return None
