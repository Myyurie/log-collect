# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Common implementation for Webhook-type notification channels.

Channels differ only in "how to render the unified message into the JSON the platform requires + how to judge success";
sending/receiving, timeouts, and exception folding are handled uniformly here, and subclasses only override:
- build_payload(message) -> dict
- check_response(status, body) -> str | None   # Return None for success, otherwise return an error description
"""

import json
import urllib.request

from core.config import settings
from core.notify.base import BaseChannel, NotificationMessage, SendResult


class WebhookChannel(BaseChannel):
    """Base class for notification channels that send via HTTP POST JSON."""

    default_timeout: int = 30

    def __init__(self, config: dict) -> None:
        super().__init__(config)
        self.timeout = int(config.get("timeout") or settings.notification_send_timeout)

    # ---------- Implemented by subclasses ----------
    def _webhook_url(self) -> str:
        """Target Webhook address (each channel parses and validates it in __init__ and returns it)."""
        return self.webhook  # type: ignore[attr-defined]

    def build_payload(self, message: NotificationMessage) -> dict:
        raise NotImplementedError

    def check_response(self, status: int, body: str) -> str | None:
        """Default: 2xx means success. Channels with business error codes on the platform override this method."""
        if 200 <= status < 300:
            return None
        return f"HTTP {status}: {body[:300]}"

    # ---------- Sending ----------
    def _post(self, url: str, payload: dict) -> tuple[int, str]:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            return response.status, response.read().decode("utf-8", errors="replace")

    def send(self, message: NotificationMessage) -> SendResult:
        try:
            status, body = self._post(self._webhook_url(), self.build_payload(message))
            error = self.check_response(status, body)
            return SendResult(ok=error is None, error=error)
        except Exception as exc:  # noqa: BLE001 Fold any failure into the result; never throw
            return SendResult(ok=False, error=str(exc))


def text_of(message: NotificationMessage) -> str:
    """Plain-text concatenation of title + content, used by channels that don't support structured messages."""
    return f"{message.title}\n{message.content}"
