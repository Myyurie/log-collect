# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""LLM client base class: a unified call interface that abstracts away differences between API formats.

Each adapter is responsible for just three things: URL assembly, authentication, and request/response structure conversion.
"""

from abc import ABC, abstractmethod
from typing import List, Optional

import httpx

from i18n.catalog import MESSAGES, translate
from i18n.context import current_locale


class LLMError(Exception):
    """Unified LLM call exception; keeps the original status code and response body for troubleshooting.

    The message can be a plain text OR a message-catalog key (`error.llm.*`) plus params.
    When it is a key, `str(exc)` renders it per the current request locale, so callers that
    wrap it (e.g. `f"AI call failed: {exc}"`) still surface localized text.
    """

    def __init__(self, message: str, status_code: Optional[int] = None, body: Optional[str] = None, **params):
        self.key = message
        self.params = params
        self.status_code = status_code
        self.body = body
        super().__init__(message)

    @property
    def is_key(self) -> bool:
        return self.key in MESSAGES

    def __str__(self) -> str:
        if self.is_key:
            return translate(self.key, current_locale(), **self.params)
        return self.key


class LLMClient(ABC):
    """Unified call interface.

    A provider only needs the base_url / api_key / selected_model / api_format attributes;
    it can be an ORM model instance or a manually constructed config object.
    """

    def __init__(self, provider):
        self.provider = provider

    @abstractmethod
    def chat(
        self,
        messages: List[dict],
        system: Optional[str] = None,
        model: Optional[str] = None,
        max_tokens: int = 16384,
        timeout: float = 120.0,
    ) -> str:
        """Send a conversation and return the text reply. messages is a list of [{"role": "...", "content": "..."}]."""

    def _finish(self, text: str, truncated: bool, max_tokens: int) -> str:
        """Final check: raise if truncated by max_tokens; don't silently return an empty string or half a body.

        Reasoning models also count thinking tokens toward max_tokens; when thinking is long, the body may output
        not a single character, and the caller only sees an empty string, mistakenly concluding "the model returned empty content".
        """
        if truncated:
            if not text.strip():
                detail = translate("error.llm.truncated_empty", current_locale())
            else:
                detail = translate("error.llm.truncated_short", current_locale(), chars=len(text))
            raise LLMError(
                "error.llm.truncated", max_tokens=max_tokens, detail=detail
            )
        return text

    def list_models(self, timeout: float = 30.0) -> List[str]:
        """Fetch the provider's list of available model ids, for the model selector on the config page."""
        raise LLMError("error.llm.models_unsupported", name=type(self).__name__)

    def post_json(self, url: str, headers: dict, body: dict, timeout: float) -> dict:
        try:
            resp = httpx.post(url, headers=headers, json=body, timeout=timeout)
        except httpx.HTTPError as e:
            raise LLMError("error.llm.request_failed", error=str(e)) from e
        return self._check(resp)

    def get_json(self, url: str, headers: dict, timeout: float) -> dict:
        try:
            resp = httpx.get(url, headers=headers, timeout=timeout)
        except httpx.HTTPError as e:
            raise LLMError("error.llm.request_failed", error=str(e)) from e
        return self._check(resp)

    def get_first_json(
        self, urls: List[str], headers: dict, timeout: float, what: str = "what.endpoint"
    ) -> dict:
        """Try the candidate addresses in order and return the first successful response.

        Proxies don't use consistent paths for the same capability (e.g. DeepSeek's Anthropic-compatible entry has
        no /v1/models, and the model list lives at the site root path), so only continue to the next address on 404/405;
        auth failures, network errors, etc. won't be helped by another address, so let them propagate directly.
        """
        attempts = []
        for url in urls:
            try:
                return self.get_json(url, headers, timeout)
            except LLMError as e:
                attempts.append(f"{url} ({e.status_code or 'ERR'})")
                if e.status_code not in (404, 405):
                    raise
        raise LLMError(
            "error.llm.endpoint_unavailable",
            what=translate(what, current_locale()) if what in MESSAGES else what,
            tried="; ".join(attempts),
        )

    @staticmethod
    def _check(resp) -> dict:
        if resp.status_code >= 400:
            raise LLMError(
                "error.llm.http_status",
                status_code=resp.status_code,
                body=resp.text,
                code=resp.status_code,
                snippet=resp.text[:2000],
            )
        return resp.json()

    @staticmethod
    def join_url(base_url: str, path: str) -> str:
        return base_url.rstrip("/") + path

