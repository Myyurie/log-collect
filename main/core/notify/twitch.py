# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Twitch notification channel: the official Helix chat API (POST /helix/chat/messages).

config JSON convention:
{
  "client_id": "x0xxxx",              // your app's Client ID
  "access_token": "xxxxxxxx",         // OAuth token with the chat:edit and user:write:chat scopes
  "broadcaster_id": "12345678",       // target channel (streamer) ID
  "sender_id": "87654321",            // ID of the user sending the message (must match the token owner)
  "timeout": 30
}

Twitch doesn't provide an Incoming Webhook and only exposes the official API, so it relies on an OAuth token and
sends messages to the specified channel as the bot/sender. Once the token expires, the config must be updated manually.
"""

import json
import urllib.error
import urllib.request

from core.config import settings
from core.notify.base import (
    BaseChannel,
    ChannelConfigError,
    NotificationMessage,
    SendResult,
    register_channel,
)

_TWITCH_API = "https://api.twitch.tv/helix/chat/messages"


@register_channel
class TwitchChannel(BaseChannel):
    channel_type = "twitch"

    def __init__(self, config: dict) -> None:
        super().__init__(config)
        client_id = (config.get("client_id") or "").strip()
        access_token = (config.get("access_token") or "").strip()
        broadcaster_id = (config.get("broadcaster_id") or "").strip()
        sender_id = (config.get("sender_id") or "").strip()
        if not client_id:
            raise ChannelConfigError("twitch channel missing client_id")
        if not access_token:
            raise ChannelConfigError("twitch channel missing access_token")
        if not broadcaster_id:
            raise ChannelConfigError("twitch channel missing broadcaster_id")
        if not sender_id:
            raise ChannelConfigError("twitch channel missing sender_id")
        self.client_id = client_id
        self.access_token = access_token
        self.broadcaster_id = broadcaster_id
        self.sender_id = sender_id
        self.timeout = int(config.get("timeout") or settings.notification_send_timeout)

    def _build_message(self, message: NotificationMessage) -> str:
        # Twitch's per-message limit is 500 characters; longer messages are rejected, so truncate proactively
        text = f"{message.title} | {message.content}"
        return text[:500]

    def send(self, message: NotificationMessage) -> SendResult:
        body = json.dumps(
            {
                "broadcaster_id": self.broadcaster_id,
                "sender_id": self.sender_id,
                "message": self._build_message(message),
            }
        ).encode("utf-8")
        request = urllib.request.Request(
            _TWITCH_API,
            data=body,
            headers={
                "Authorization": f"Bearer {self.access_token}",
                "Client-Id": self.client_id,
                "Content-Type": "application/json; charset=utf-8",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                raw = response.read().decode("utf-8", errors="replace")
            data = json.loads(raw) if raw else {}
            # On success returns 200 + data[].is_sent=true; when rate-limited/banned, is_sent=false + drop_reason
            entries = data.get("data") or []
            if entries and entries[0].get("is_sent") is False:
                reason = entries[0].get("drop_reason") or {}
                return SendResult(ok=False, error=f"not sent: {reason}")
            return SendResult(ok=True)
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:300]
            return SendResult(ok=False, error=f"HTTP {exc.code}: {detail}")
        except Exception as exc:  # noqa: BLE001
            return SendResult(ok=False, error=str(exc))
