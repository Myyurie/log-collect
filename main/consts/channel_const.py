# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Notification channel constants: display info for implemented channel types.

When adding a channel: implement a BaseChannel subclass, import it in core/notify/__init__.py,
then register its display info here. Registered types without an entry fall back to their type name.
"""

SYSTEM_CHANNEL_TYPES: dict[str, dict[str, str]] = {
    "email": {"label": "Email", "desc": "SMTP email notification", "icon": "Message"},
    "feishu": {"label": "Feishu", "desc": "Feishu custom bot", "icon": "Promotion"},
    "dingtalk": {"label": "DingTalk", "desc": "DingTalk custom bot", "icon": "ChatDotRound"},
    "wecom": {"label": "WeCom", "desc": "WeCom group bot", "icon": "ChatLineRound"},
    "discord": {"label": "Discord", "desc": "Discord channel webhook", "icon": "ChatDotRound"},
    "slack": {"label": "Slack", "desc": "Slack incoming webhook", "icon": "ChatLineRound"},
    "mattermost": {"label": "Mattermost", "desc": "Mattermost incoming webhook", "icon": "ChatSquare"},
    "googlechat": {"label": "Google Chat", "desc": "Google Chat space webhook", "icon": "ChatRound"},
    "msteams": {"label": "Microsoft Teams", "desc": "Teams incoming webhook", "icon": "Connection"},
    "twitch": {"label": "Twitch", "desc": "Twitch channel chat message", "icon": "VideoCamera"},
    "webhook": {"label": "Webhook", "desc": "Generic HTTP webhook (POST JSON)", "icon": "Link"},
}


def channel_meta(channel_type: str) -> dict[str, str]:
    """Get display info by type; types without an entry fall back to the type name."""
    meta = SYSTEM_CHANNEL_TYPES.get(channel_type) or {}
    return {
        "value": channel_type,
        "label": meta.get("label") or channel_type,
        "desc": meta.get("desc") or "",
        "icon": meta.get("icon") or "Bell",
    }
