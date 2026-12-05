# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Auth: static Bearer token (constant-time comparison).

The token may only be called by the server-side holder; within the container network
only trusted services like web_api should have it.
"""

import hmac

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import settings

_bearer = HTTPBearer(auto_error=False)


def require_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> None:
    if settings.docker_allow_anonymous:
        return
    if credentials is None or not hmac.compare_digest(
        credentials.credentials, settings.bearer_token
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )
