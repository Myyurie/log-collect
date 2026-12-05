# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Slack notification channel: Incoming Webhook.

config JSON convention:
{
  "webhook": "https://hooks.slack.com/services/xxx/yyy/zzz",
  "timeout": 30
}

Slack returns the plain text `ok` on success; returns an error string on failure.
"""

from core.notify.base import (
    ChannelConfigError,
    NotificationMessage,
    register_channel,
)
from core.notify.webhook_base import WebhookChannel, text_of

_LEVEL_EMOJI = {"error": ":red_circle:", "warn": ":warning:", "info": ":large_blue_circle:", "debug": ":white_circle:"}


@register_channel
class SlackChannel(WebhookChannel):
    channel_type = "slack"

    def __init__(self, config: dict) -> None:
        super().__init__(config)
        webhook = (config.get("webhook") or "").strip()
        if not webhook:
            raise ChannelConfigError("slack channel missing webhook")
        self.webhook = webhook

    def build_payload(self, message: NotificationMessage) -> dict:
        emoji = _LEVEL_EMOJI.get(message.level, _LEVEL_EMOJI["info"])
        return {"text": f"{emoji} {text_of(message)}"}

    def check_response(self, status: int, body: str) -> str | None:
        # Slack indicates success with 200 + the text `ok`; on error it's still 200 but the body isn't ok
        if status != 200:
            return f"HTTP {status}: {body[:300]}"
        if body.strip() != "ok":
            return body[:300]
        return None
