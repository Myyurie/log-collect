# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Discord notification channel: channel Webhook (`/api/webhooks/<id>/<token>`).

config JSON convention:
{
  "webhook": "https://discord.com/api/webhooks/xxxx/yyyy",
  "username": "LogSentry",     // optional, overrides the display name
  "timeout": 30
}

Discord returns 204 No Content on success; no need to parse the response body.
"""

from core.notify.base import ChannelConfigError, NotificationMessage, register_channel
from core.notify.webhook_base import WebhookChannel

# Alert level -> Discord embed color (decimal)
_LEVEL_COLOR = {
    "error": 0xE5484D,
    "warn": 0xF5A524,
    "info": 0x3B82F6,
    "debug": 0x8B8D98,
}


@register_channel
class DiscordChannel(WebhookChannel):
    channel_type = "discord"

    def __init__(self, config: dict) -> None:
        super().__init__(config)
        webhook = (config.get("webhook") or "").strip()
        if not webhook:
            raise ChannelConfigError("discord channel missing webhook")
        self.webhook = webhook
        self.username = (config.get("username") or "").strip()

    def build_payload(self, message: NotificationMessage) -> dict:
        payload: dict = {
            "embeds": [
                {
                    "title": message.title,
                    "description": message.content,
                    "color": _LEVEL_COLOR.get(message.level, _LEVEL_COLOR["info"]),
                }
            ]
        }
        if self.username:
            payload["username"] = self.username
        return payload
