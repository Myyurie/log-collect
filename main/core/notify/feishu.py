# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Feishu custom bot alert push channel: implemented with the urllib standard library, zero extra dependencies.

config JSON convention (notification_channel.config):
{
  "webhook": "https://open.feishu.cn/open-apis/bot/v2/hook/xxxxxxxx",
  "secret": "signature verification key (required when the bot has signing enabled, otherwise leave empty)",
  "msg_type": "text",           // text / interactive, defaults to text
  "timeout": 30
}

Feishu success indicators in the response body: code=0 for the new API, StatusCode=0 for the old API; both are accepted.
"""

import base64
import hashlib
import hmac
import json
import time
import urllib.request

from core.config import settings
from core.notify.base import (
    BaseChannel,
    ChannelConfigError,
    NotificationMessage,
    SendResult,
    register_channel,
)

# Card title color scheme, corresponding to NotificationMessage.level
_LEVEL_TEMPLATE = {
    "error": "red",
    "warn": "orange",
    "info": "blue",
    "debug": "grey",
}


@register_channel
class FeishuChannel(BaseChannel):
    channel_type = "feishu"

    def __init__(self, config: dict) -> None:
        super().__init__(config)
        webhook = (config.get("webhook") or "").strip()
        if not webhook:
            raise ChannelConfigError("feishu channel missing webhook")
        self.webhook = webhook
        self.secret = (config.get("secret") or "").strip()
        self.msg_type = (config.get("msg_type") or "text").strip() or "text"
        self.timeout = int(config.get("timeout") or settings.notification_send_timeout)

    def _sign(self, timestamp: int) -> str:
        """Signing: use "{timestamp}\\n{secret}" as the string to sign, HMAC-SHA256 with secret as the key, then base64."""
        string_to_sign = f"{timestamp}\n{self.secret}"
        digest = hmac.new(
            string_to_sign.encode("utf-8"), digestmod=hashlib.sha256
        ).digest()
        return base64.b64encode(digest).decode("utf-8")

    def _build_payload(self, message: NotificationMessage) -> dict:
        if self.msg_type == "interactive":
            payload = {
                "msg_type": "interactive",
                "card": {
                    "config": {"wide_screen_mode": True},
                    "header": {
                        "template": _LEVEL_TEMPLATE.get(message.level, "blue"),
                        "title": {"tag": "plain_text", "content": message.title},
                    },
                    "elements": [
                        {"tag": "div", "text": {"tag": "lark_md", "content": message.content}}
                    ],
                },
            }
        else:
            payload = {
                "msg_type": "text",
                "content": {"text": f"{message.title}\n{message.content}"},
            }

        if self.secret:
            timestamp = int(time.time())
            payload["timestamp"] = str(timestamp)
            payload["sign"] = self._sign(timestamp)
        return payload

    def send(self, message: NotificationMessage) -> SendResult:
        try:
            body = json.dumps(self._build_payload(message), ensure_ascii=False).encode("utf-8")
            request = urllib.request.Request(
                self.webhook,
                data=body,
                headers={"Content-Type": "application/json; charset=utf-8"},
                method="POST",
            )
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                raw = response.read().decode("utf-8", errors="replace")

            try:
                result = json.loads(raw)
            except ValueError:
                result = {}
            if result.get("code") not in (None, 0) or result.get("StatusCode") not in (None, 0):
                return SendResult(ok=False, error=raw)
            return SendResult(ok=True)
        except Exception as exc:  # noqa: BLE001 Fold any failure into the result; never throw
            return SendResult(ok=False, error=str(exc))
