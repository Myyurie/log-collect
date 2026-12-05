# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Generic Webhook notification channel: POST a JSON payload to any HTTP endpoint.

config JSON convention:
{
  "url": "https://example.com/hook",
  "headers": {"X-Token": "xxx"},   // optional, additional request headers
  "timeout": 30
}

Request body (fixed structure, easy for the integrating party to parse):
{
  "title": "[log-collect]-[Project] alert",
  "content": "Project: xxx\nlevel: error\n...",
  "level": "error",                 // error / warn / info / debug
  "project_names": ["xxx"]
}

2xx is treated as success; for other status codes, the first 300 characters of the response body are included in the error message.
"""

from core.notify.base import (
    ChannelConfigError,
    NotificationMessage,
    register_channel,
)
from core.notify.webhook_base import WebhookChannel


@register_channel
class GenericWebhookChannel(WebhookChannel):
    channel_type = "webhook"

    def __init__(self, config: dict) -> None:
        super().__init__(config)
        url = (config.get("url") or "").strip()
        if not url:
            raise ChannelConfigError("webhook channel missing url")
        self.webhook = url
        headers = config.get("headers") or {}
        if not isinstance(headers, dict):
            raise ChannelConfigError("webhook channel headers must be an object")
        self.headers = {str(k): str(v) for k, v in headers.items() if k}

    def build_payload(self, message: NotificationMessage) -> dict:
        return {
            "title": message.title,
            "content": message.content,
            "level": message.level,
            "project_names": message.project_names,
        }

    def _post(self, url: str, payload: dict):
        """Reuses the base class logic, additionally carrying custom request headers."""
        import json
        import urllib.request

        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers = {
            "Content-Type": "application/json; charset=utf-8",
            **self.headers,
        }
        request = urllib.request.Request(
            url, data=body, headers=headers, method="POST"
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            return response.status, response.read().decode("utf-8", errors="replace")
