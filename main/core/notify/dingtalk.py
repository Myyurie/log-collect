# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""DingTalk custom-bot alert push channel: urllib standard library, zero extra dependencies.

config JSON convention (notification_channel.config):
{
  "webhook": "https://oapi.dingtalk.com/robot/send?access_token=xxxxxxxx",
  "secret": "signature key (required when the bot uses "加签", otherwise leave empty)",
  "at_mobiles": ["13800000000"],   // optional, @ these phone numbers
  "at_all": false,                 // optional, @ everyone
  "timeout": 30
}

DingTalk success: response body errcode == 0.
Signing: sign = base64(HMAC-SHA256(secret, f"{timestamp}\\n{secret}")), timestamp in milliseconds.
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


@register_channel
class DingTalkChannel(BaseChannel):
    channel_type = "dingtalk"

    def __init__(self, config: dict) -> None:
        super().__init__(config)
        webhook = (config.get("webhook") or "").strip()
        if not webhook:
            raise ChannelConfigError("dingtalk channel missing webhook")
        self.webhook = webhook
        self.secret = (config.get("secret") or "").strip()
        raw_mobiles = config.get("at_mobiles") or []
        if not isinstance(raw_mobiles, list):
            raise ChannelConfigError("dingtalk at_mobiles must be a list")
        self.at_mobiles = [str(m).strip() for m in raw_mobiles if str(m).strip()]
        self.at_all = bool(config.get("at_all", False))
        self.timeout = int(config.get("timeout") or settings.notification_send_timeout)

    def _sign(self, timestamp_ms: int) -> str:
        """DingTalk signing: HMAC-SHA256 with secret as key over "{timestamp}\\n{secret}", then base64."""
        string_to_sign = f"{timestamp_ms}\n{self.secret}"
        digest = hmac.new(
            self.secret.encode("utf-8"),
            string_to_sign.encode("utf-8"),
            digestmod=hashlib.sha256,
        ).digest()
        return base64.b64encode(digest).decode("utf-8")

    def _signed_url(self) -> str:
        if not self.secret:
            return self.webhook
        timestamp = int(time.time() * 1000)
        sign = self._sign(timestamp)
        sep = "&" if "?" in self.webhook else "?"
        return f"{self.webhook}{sep}timestamp={timestamp}&sign={sign}"

    def _build_payload(self, message: NotificationMessage) -> dict:
        return {
            "msgtype": "markdown",
            "markdown": {
                "title": message.title,
                "text": f"### {message.title}\n\n{message.content}",
            },
            "at": {
                "atMobiles": self.at_mobiles,
                "isAtAll": self.at_all,
            },
        }

    def send(self, message: NotificationMessage) -> SendResult:
        try:
            body = json.dumps(self._build_payload(message), ensure_ascii=False).encode("utf-8")
            request = urllib.request.Request(
                self._signed_url(),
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
            if result.get("errcode") not in (None, 0):
                return SendResult(ok=False, error=result.get("errmsg") or raw)
            return SendResult(ok=True)
        except Exception as exc:  # noqa: BLE001 Fold any failure into the result; never throw
            return SendResult(ok=False, error=str(exc))
