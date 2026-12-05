# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Google Gemini API adapter.

Authentication: x-goog-api-key request header (avoids the key appearing in URL logs).
Role mapping: assistant maps to Gemini's model role; system goes through systemInstruction.
"""

from typing import List, Optional

from .base import LLMClient, LLMError


class GeminiClient(LLMClient):

    def chat(
        self,
        messages: List[dict],
        system: Optional[str] = None,
        model: Optional[str] = None,
        max_tokens: int = 16384,
        timeout: float = 120.0,
    ) -> str:
        model = model or self.provider.selected_model
        contents = [
            {
                "role": "model" if msg.get("role") == "assistant" else "user",
                "parts": [{"text": msg.get("content", "")}],
            }
            for msg in messages
        ]
        body = {"contents": contents, "maxOutputTokens": max_tokens}
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}

        # base_url may or may not include /v1beta
        base = self.provider.base_url.rstrip("/")
        url = (base + f"/models/{model}:generateContent") if base.endswith("/v1beta") else (
            base + f"/v1beta/models/{model}:generateContent"
        )
        headers = {
            "x-goog-api-key": self.provider.api_key,
            "content-type": "application/json",
        }
        data = self.post_json(url, headers, body, timeout)

        try:
            candidate = data["candidates"][0]
            text = "".join(part.get("text", "") for part in candidate["content"]["parts"])
        except (KeyError, IndexError, TypeError) as e:
            raise LLMError("error.llm.bad_response", data=data) from e
        return self._finish(text, candidate.get("finishReason") == "MAX_TOKENS", max_tokens)

    def list_models(self, timeout: float = 30.0) -> List[str]:
        base = self.provider.base_url.rstrip("/")
        if base.endswith("/v1beta") or base.endswith("/v1"):
            urls = [base + "/models"]
        else:
            urls = [base + "/v1beta/models", base + "/v1/models"]
        headers = {"x-goog-api-key": self.provider.api_key}
        data = self.get_first_json(urls, headers, timeout, what="what.model_list_endpoint")
        try:
            # name looks like "models/gemini-2.5-flash"; strip the prefix and keep only the model id
            return [item["name"].removeprefix("models/") for item in data["models"]]
        except (KeyError, TypeError, AttributeError) as e:
            raise LLMError("error.llm.bad_response", data=data) from e
