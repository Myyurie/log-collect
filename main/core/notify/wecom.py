# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""WeCom (企业微信) group-bot alert push channel: urllib standard library, zero extra dependencies.

config JSON convention (notification_channel.config):
{
  "webhook": "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxxxxxxx",
  "msg_type": "markdown",          // markdown / text, defaults to markdown
  "mentioned_mobiles": ["13800000000"],  // optional, @ these phone numbers (text messages only)
  "mentioned_all": false,          // optional, @ everyone (text messages only)
  "timeout": 30
}

WeCom success: response body errcode == 0. No signing required (the key is embedded in the webhook URL).
Note: markdown content is capped at 4096 bytes; long summaries may be truncated by WeCom.
"""

import json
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
class WeComChannel(BaseChannel):
    channel_type = "wecom"

    def __init__(self, config: dict) -> None:
        super().__init__(config)
        webhook = (config.get("webhook") or "").strip()
        if not webhook:
            raise ChannelConfigError("wecom channel missing webhook")
        self.webhook = webhook
        self.msg_type = (config.get("msg_type") or "markdown").strip() or "markdown"
        raw_mobiles = config.get("mentioned_mobiles") or []
        if not isinstance(raw_mobiles, list):
            raise ChannelConfigError("wecom mentioned_mobiles must be a list")
        self.mentioned_mobiles = [str(m).strip() for m in raw_mobiles if str(m).strip()]
        self.mentioned_all = bool(config.get("mentioned_all", False))
        self.timeout = int(config.get("timeout") or settings.notification_send_timeout)

    def _build_payload(self, message: NotificationMessage) -> dict:
        if self.msg_type == "text":
            payload = {
                "msgtype": "text",
                "text": {
                    "content": f"{message.title}\n{message.content}",
                    "mentioned_mobile_list": (
                        ["@all"] if self.mentioned_all else self.mentioned_mobiles
                    ),
                },
            }
        else:
            # Markdown: title as a heading, body as-is. @ mentions are not supported in markdown type.
            payload = {
                "msgtype": "markdown",
                "markdown": {"content": f"## {message.title}\n{message.content}"},
            }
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
            if result.get("errcode") not in (None, 0):
                return SendResult(ok=False, error=result.get("errmsg") or raw)
            return SendResult(ok=True)
        except Exception as exc:  # noqa: BLE001 Fold any failure into the result; never throw
            return SendResult(ok=False, error=str(exc))
