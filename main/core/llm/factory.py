# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Client factory: dispatches to the corresponding adapter based on provider.api_format."""

from .anthropic_client import AnthropicMessagesClient
from .base import LLMClient, LLMError
from .gemini_client import GeminiClient
from .openai_chat_client import OpenAIChatClient
from .openai_responses_client import OpenAIResponsesClient

CLIENT_REGISTRY = {
    "anthropic_messages": AnthropicMessagesClient,
    "openai_chat_completions": OpenAIChatClient,
    "openai_responses": OpenAIResponsesClient,
    "google_gemini": GeminiClient,
}


def supported_formats():
    return list(CLIENT_REGISTRY)


def get_client(provider) -> LLMClient:
    fmt = getattr(provider, "api_format", None)
    cls = CLIENT_REGISTRY.get(fmt)
    if cls is None:
        raise LLMError("error.llm.unsupported_format", format=fmt)
    return cls(provider)
