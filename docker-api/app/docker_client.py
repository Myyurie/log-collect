# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Docker Engine API client: HTTP over the host unix socket."""

import httpx

from app.config import settings


def create_client(*, read_timeout: float | None = 30.0) -> httpx.AsyncClient:
    """Create a new short-lived client per call; in streaming scenarios the caller holds it until the stream ends."""
    return httpx.AsyncClient(
        base_url="http://docker",
        transport=httpx.AsyncHTTPTransport(uds=settings.docker_socket),
        timeout=httpx.Timeout(connect=10.0, read=read_timeout, write=30.0, pool=10.0),
    )


def error_message(resp: httpx.Response) -> str:
    """The Docker error body is {"message": "..."}; fall back to the status phrase if unavailable."""
    try:
        return str(resp.json().get("message") or resp.reason_phrase)
    except ValueError:
        return resp.text.strip() or resp.reason_phrase
