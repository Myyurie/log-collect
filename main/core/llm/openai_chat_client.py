# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""OpenAI Chat Completions API adapter.

Compatible with various OpenAI-format relay/self-hosted services (DeepSeek, Qwen, vLLM, etc.).
Authentication: Authorization: Bearer.
"""

from typing import List, Optional

from .base import LLMClient, LLMError


class OpenAIChatClient(LLMClient):

    def chat(
        self,
        messages: List[dict],
        system: Optional[str] = None,
        model: Optional[str] = None,
        max_tokens: int = 16384,
        timeout: float = 120.0,
    ) -> str:
        model = model or self.provider.selected_model
        full_messages = ([{"role": "system", "content": system}] if system else []) + list(messages)
        body = {"model": model, "messages": full_messages, "max_tokens": max_tokens}

        url = self.join_url(self.provider.base_url, "/chat/completions")
        headers = {
            "Authorization": f"Bearer {self.provider.api_key}",
            "content-type": "application/json",
        }
        data = self.post_json(url, headers, body, timeout)

        try:
            choice = data["choices"][0]
            text = choice["message"]["content"] or ""
        except (KeyError, IndexError, TypeError) as e:
            raise LLMError("error.llm.bad_response", data=data) from e
        return self._finish(text, choice.get("finish_reason") == "length", max_tokens)

    def list_models(self, timeout: float = 30.0) -> List[str]:
        url = self.join_url(self.provider.base_url, "/models")
        headers = {"Authorization": f"Bearer {self.provider.api_key}"}
        data = self.get_json(url, headers, timeout)
        try:
            return [item["id"] for item in data["data"]]
        except (KeyError, TypeError) as e:
            raise LLMError("error.llm.bad_response", data=data) from e
