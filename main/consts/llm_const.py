# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""LLM constants: API format enum and display info.

When adding an API format: implement the adapter in core/llm and register it with the factory,
then register its display info here; web_api / the frontend display based on it.
"""

API_FORMAT_META: dict[str, dict[str, str]] = {
    "anthropic_messages": {
        "label": "Anthropic Messages",
        "desc": "Claude official /v1/messages API",
        "base_url_hint": "https://api.anthropic.com",
    },
    "openai_chat_completions": {
        "label": "OpenAI Chat Completions",
        "desc": "OpenAI and compatible services (DeepSeek, Qwen, vLLM, etc.)",
        "base_url_hint": "https://api.openai.com/v1",
    },
    "openai_responses": {
        "label": "OpenAI Responses API",
        "desc": "OpenAI's newer /responses API",
        "base_url_hint": "https://api.openai.com/v1",
    },
    "google_gemini": {
        "label": "Google Gemini",
        "desc": "Gemini generateContent API",
        "base_url_hint": "https://generativelanguage.googleapis.com",
    },
}


def api_format_meta(api_format: str) -> dict[str, str]:
    """Get display info by format; formats without an entry fall back to the format name."""
    meta = API_FORMAT_META.get(api_format) or {}
    return {
        "value": api_format,
        "label": meta.get("label") or api_format,
        "desc": meta.get("desc") or "",
        "base_url_hint": meta.get("base_url_hint") or "",
    }
