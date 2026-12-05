# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Anthropic Messages API adapter.

Authentication: x-api-key request header + anthropic-version.
"""

from typing import List, Optional

from .base import LLMClient, LLMError

API_VERSION = "2023-06-01"


class AnthropicMessagesClient(LLMClient):

    def chat(
        self,
        messages: List[dict],
        system: Optional[str] = None,
        model: Optional[str] = None,
        max_tokens: int = 16384,
        timeout: float = 120.0,
    ) -> str:
        model = model or self.provider.selected_model
        body = {"model": model, "max_tokens": max_tokens, "messages": messages}
        if system:
            body["system"] = system

        # base_url may be https://api.anthropic.com, or a /v1-style one; avoid producing /v1/v1
        base = self.provider.base_url.rstrip("/")
        url = (base + "/messages") if base.endswith("/v1") else (base + "/v1/messages")
        headers = {
            "x-api-key": self.provider.api_key,
            "anthropic-version": API_VERSION,
            "content-type": "application/json",
        }
        data = self.post_json(url, headers, body, timeout)

        try:
            text = "".join(
                block.get("text", "") for block in data["content"] if block.get("type") == "text"
            )
        except (KeyError, TypeError) as e:
            raise LLMError("error.llm.bad_response", data=data) from e
        return self._finish(text, data.get("stop_reason") == "max_tokens", max_tokens)

    def list_models(self, timeout: float = 30.0) -> List[str]:
        base = self.provider.base_url.rstrip("/")
        # The official entry is /v1/models; proxy entries (e.g. DeepSeek /anthropic) often put the model list
        # at the site root path /models and have no /v1/models under the proxy, so try both
        root = base[: -len("/anthropic")] if base.endswith("/anthropic") else base
        if base.endswith("/v1"):
            urls = [base + "/models"]
        else:
            urls = [base + "/v1/models", root + "/models"]
        headers = {
            "x-api-key": self.provider.api_key,
            "anthropic-version": API_VERSION,
        }
        data = self.get_first_json(urls, headers, timeout, what="what.model_list_endpoint")
        try:
            return [item["id"] for item in data["data"]]
        except (KeyError, TypeError) as e:
            raise LLMError("error.llm.bad_response", data=data) from e
