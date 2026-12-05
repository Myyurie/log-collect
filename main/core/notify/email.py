# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Email notification channel: implemented with the smtplib standard library, zero extra dependencies.

config JSON convention (notification_channel.config):
{
  "smtp_host": "smtp.qq.com",
  "smtp_port": 465,
  "use_ssl": true,
  "username": "x@qq.com",
  "password": "app password",
  "sender": "x@qq.com",
  "recipients": ["a@example.com"],
  "timeout": 30
}
"""

import smtplib
from email.header import Header
from email.mime.text import MIMEText

from core.config import settings
from core.notify.base import (
    BaseChannel,
    ChannelConfigError,
    NotificationMessage,
    SendResult,
    register_channel,
)


@register_channel
class EmailChannel(BaseChannel):
    channel_type = "email"

    def __init__(self, config: dict) -> None:
        super().__init__(config)
        host = (config.get("smtp_host") or "").strip()
        recipients = config.get("recipients") or []
        if not host:
            raise ChannelConfigError("email channel missing smtp_host")
        if not recipients:
            raise ChannelConfigError("email channel missing recipients")
        self.smtp_host = host
        self.smtp_port = int(config.get("smtp_port") or 465)
        self.use_ssl = bool(config.get("use_ssl", True))
        self.username = config.get("username") or ""
        self.password = config.get("password") or ""
        self.sender = config.get("sender") or self.username
        self.recipients = [r for r in recipients if r and r.strip()]
        self.timeout = int(config.get("timeout") or settings.notification_send_timeout)

    def send(self, message: NotificationMessage) -> SendResult:
        try:
            mime = MIMEText(message.content, "plain", "utf-8")
            mime["Subject"] = Header(message.title, "utf-8")
            mime["From"] = self.sender
            mime["To"] = ", ".join(self.recipients)

            if self.use_ssl:
                client = smtplib.SMTP_SSL(self.smtp_host, self.smtp_port, timeout=self.timeout)
            else:
                client = smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=self.timeout)
            try:
                if not self.use_ssl and self.config.get("use_starttls"):
                    client.starttls()
                if self.username:
                    client.login(self.username, self.password)
                client.sendmail(self.sender, self.recipients, mime.as_string())
            finally:
                client.quit()
            return SendResult(ok=True)
        except Exception as exc:  # noqa: BLE001 Fold any failure into the result; never throw
            return SendResult(ok=False, error=str(exc))
