# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Microsoft Teams notification channel: Incoming Webhook (Office 365 Connector).

config JSON convention:
{
  "webhook": "https://xxx.webhook.office.com/webhookb2/...",
  "timeout": 30
}

Success returns HTTP 200 + the plain text `1`; on failure, an error text is returned.
"""

from core.notify.base import (
    ChannelConfigError,
    NotificationMessage,
    register_channel,
)
from core.notify.webhook_base import WebhookChannel

# Alert level -> MessageCard theme color
_LEVEL_COLOR = {
    "error": "E5484D",
    "warn": "F5A524",
    "info": "3B82F6",
    "debug": "8B8D98",
}


@register_channel
class MSTeamsChannel(WebhookChannel):
    channel_type = "msteams"

    def __init__(self, config: dict) -> None:
        super().__init__(config)
        webhook = (config.get("webhook") or "").strip()
        if not webhook:
            raise ChannelConfigError("msteams channel missing webhook")
        self.webhook = webhook

    def build_payload(self, message: NotificationMessage) -> dict:
        return {
            "@type": "MessageCard",
            "@context": "https://schema.org/extensions",
            "themeColor": _LEVEL_COLOR.get(message.level, _LEVEL_COLOR["info"]),
            "summary": message.title,
            "title": message.title,
            "text": message.content,
        }

    def check_response(self, status: int, body: str) -> str | None:
        # Teams always replies `1` on success
        if status != 200:
            return f"HTTP {status}: {body[:300]}"
        if body.strip() != "1":
            return body[:300]
        return None
