# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Docker management: operate the host Docker via the docker-api restricted proxy.

The proxy provides only three endpoints (list / logs / whitelist run); web_api does not directly touch
/var/run/docker.sock; permission narrowing is guaranteed by the proxy-side whitelist.
"""

import httpx

from core.config import settings
from i18n.catalog import translate
from i18n.context import current_locale
from models.admin import Admin
from web_api.crud.project_container_crud import project_container_crud
from web_api.service import admin_service
from web_api.utils.errors import NotFoundError, WebAPIError


def _client() -> httpx.AsyncClient:
    if not settings.docker_api_url:
        raise WebAPIError("error.docker.unconfigured")
    return httpx.AsyncClient(
        base_url=settings.docker_api_url.rstrip("/"),
        headers={"Authorization": f"Bearer {settings.resolved_docker_api_token}"},
        timeout=settings.docker_api_timeout,
    )


async def _request(method: str, path: str, **kwargs) -> dict:
    try:
        async with _client() as client:
            resp = await client.request(method, path, **kwargs)
    except httpx.HTTPError as exc:
        raise WebAPIError("error.docker.unreachable", error=str(exc)) from exc

    if resp.status_code == 404:
        raise NotFoundError("error.not_found.resource")
    if resp.status_code in (400, 403, 409, 502):
        raise WebAPIError(_error_detail(resp))
    if resp.status_code != 200:
        raise WebAPIError("error.docker.bad_status", status=resp.status_code, detail=_error_detail(resp))

    body = resp.json()
    if body.get("code") != 0:
        raise WebAPIError(body.get("message") or "error.docker.failed")
    return body.get("data")


def _error_detail(resp: httpx.Response) -> str:
    try:
        return str(resp.json().get("detail") or resp.text)
    except ValueError:
        return resp.text or translate("error.docker.failed", current_locale())


async def list_containers() -> dict:
    return await _request("GET", "/api/v1/containers")


def _container_owner_ids(db, admin: Admin) -> tuple[bool, set[str]]:
    """The set of container names "registered to a project" within the current administrator's visible range.

    Returns (trust_all, set):
    - A global super holds (True, set()): not narrowed by project level, sees all containers;
    - Others (False, names): only includes containers registered under visible project names; all other containers are excluded.
    """
    if admin_service.is_unrestricted(admin):
        return True, set()
    visible = admin_service.visible_project_ids(db, admin)
    rows = project_container_crud.list_all_latest(db)
    return False, {
        (r.container_name or "").lstrip("/")
        for r in rows
        if r.project_id in visible and r.container_name
    }


async def list_containers_visible(db, admin: Admin) -> dict:
    """Container list narrowed by permission: non-super only returns containers registered to visible projects."""
    data = await list_containers()
    trust_all, managed = _container_owner_ids(db, admin)
    if trust_all:
        return data
    items = [
        item for item in data.get("items", [])
        if (item.get("name") or "").lstrip("/") in managed
    ]
    return {"total": len(items), "items": items}


async def ensure_container_visible(db, admin: Admin, container: str) -> None:
    """Pre-check before container log access: non-super can only read containers registered to visible projects; otherwise 404."""
    trust_all, managed = _container_owner_ids(db, admin)
    if trust_all:
        return
    if container.lstrip("/") not in managed:
        raise NotFoundError("error.not_found.resource")


async def container_logs(
    container: str,
    *,
    tail: int = 200,
    timestamps: bool = False,
    since: int | None = None,
) -> dict:
    params: dict[str, str | int | bool] = {"tail": tail, "timestamps": timestamps}
    if since is not None:
        params["since"] = since
    return await _request("GET", f"/api/v1/containers/{container}/logs", params=params)


async def run_container(
    *,
    image: str,
    name: str | None,
    command: list[str],
    env: dict[str, str],
    ports: dict[str, int],
) -> dict:
    return await _request(
        "POST",
        "/api/v1/containers/run",
        json={
            "image": image,
            "name": name,
            "command": command,
            "env": env,
            "ports": ports,
        },
    )
