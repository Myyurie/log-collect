# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Business exception definitions: thrown by the service layer, uniformly converted to responses by the api layer.

message can be either a **pre-rendered text** or a key from the message catalog (`error.xxx`):
- When a key + params is passed, it is rendered per request language in the exception handler
- When a plain string is passed, it is returned as-is (compatible with call sites not yet migrated)
The determination is based on whether the key exists in catalog.MESSAGES.
"""

from i18n.catalog import MESSAGES


class WebAPIError(Exception):
    """Base class for business exceptions: code is non-zero, message is a prompt text or message key."""

    def __init__(self, message: str, code: int = 1, **params) -> None:
        self.message = message
        self.code = code
        self.params = params
        super().__init__(message)

    @property
    def is_key(self) -> bool:
        return self.message in MESSAGES


class AuthError(WebAPIError):
    """Unauthenticated / authentication failed (401)."""

    def __init__(self, message: str = "error.auth.failed", code: int = 401, **params) -> None:
        super().__init__(message, code=code, **params)


class PermissionDeniedError(WebAPIError):
    """No permission (403)."""

    def __init__(self, message: str = "error.permission.denied", code: int = 403, **params) -> None:
        super().__init__(message, code=code, **params)


class NotFoundError(WebAPIError):
    """Resource not found (404)."""

    def __init__(
        self, message: str = "error.not_found.resource", code: int = 404, **params
    ) -> None:
        super().__init__(message, code=code, **params)
