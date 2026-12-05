# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""OpenAI Responses API adapter.

Differences from Chat Completions: the endpoint is /responses, input uses input/instructions,
and the reply text is in the output_text content blocks of the output array.
"""

from typing import List, Optional

from .base import LLMClient, LLMError


class OpenAIResponsesClient(LLMClient):

    def chat(
        self,
        messages: List[dict],
        system: Optional[str] = None,
        model: Optional[str] = None,
        max_tokens: int = 16384,
        timeout: float = 120.0,
    ) -> str:
        model = model or self.provider.selected_model
        body = {"model": model, "input": messages, "max_output_tokens": max_tokens}
        if system:
            body["instructions"] = system

        url = self.join_url(self.provider.base_url, "/responses")
        headers = {
            "Authorization": f"Bearer {self.provider.api_key}",
            "content-type": "application/json",
        }
        data = self.post_json(url, headers, body, timeout)

        try:
            text = "".join(
                block.get("text", "")
                for item in data["output"]
                for block in item.get("content", [])
                if block.get("type") == "output_text"
            )
        except (KeyError, TypeError) as e:
            raise LLMError("error.llm.bad_response", data=data) from e
        # When the Responses API is truncated, status=incomplete, with the specific reason in incomplete_details.reason
        truncated = data.get("status") == "incomplete" and (
            (data.get("incomplete_details") or {}).get("reason") == "max_output_tokens"
        )
        return self._finish(text, truncated, max_tokens)

    def list_models(self, timeout: float = 30.0) -> List[str]:
        # The Responses API and Chat Completions share the /models endpoint
        url = self.join_url(self.provider.base_url, "/models")
        headers = {"Authorization": f"Bearer {self.provider.api_key}"}
        data = self.get_json(url, headers, timeout)
        try:
            return [item["id"] for item in data["data"]]
        except (KeyError, TypeError) as e:
            raise LLMError("error.llm.bad_response", data=data) from e
