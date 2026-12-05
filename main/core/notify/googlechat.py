# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Google Chat notification channel: a Space's Incoming Webhook.

config JSON convention:
{
  "webhook": "https://chat.googleapis.com/v1/spaces/xxx/messages?key=...&token=...",
  "timeout": 30
}

Success returns HTTP 200 + JSON (with a `name` field); on error, HTTP 4xx + an `error` object.
"""

from core.notify.base import (
    ChannelConfigError,
    NotificationMessage,
    register_channel,
)
from core.notify.webhook_base import WebhookChannel, text_of


@register_channel
class GoogleChatChannel(WebhookChannel):
    channel_type = "googlechat"

    def __init__(self, config: dict) -> None:
        super().__init__(config)
        webhook = (config.get("webhook") or "").strip()
        if not webhook:
            raise ChannelConfigError("googlechat channel missing webhook")
        self.webhook = webhook

    def build_payload(self, message: NotificationMessage) -> dict:
        # Chat's card message body is rather verbose; use text uniformly so log alerts are readable
        return {"text": text_of(message)}

    def check_response(self, status: int, body: str) -> str | None:
        if 200 <= status < 300:
            return None
        return f"HTTP {status}: {body[:300]}"
