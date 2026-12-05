# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Docker management routes: via the docker-api restricted proxy, not directly touching the host Docker socket.

Permission rules (consistent with admin_logs.py):
- Container list / container logs: all logged-in administrators
- Run container: global super only (creates/starts containers, a platform-level operation)
- All write operations record an operation log
"""

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from i18n.catalog import translate
from i18n.context import current_locale
from web_api.api.deps import (
    get_current_admin,
    get_db,
    log_operation,
    require_unrestricted,
)
from web_api.schemas.common import ResponseModel
from web_api.schemas.docker import DockerRunRequest
from web_api.service import docker_service

router = APIRouter(prefix="/docker", tags=["Docker"])


@router.get("/containers", summary="View containers (scoped: non-super only registered containers)")
async def list_containers(
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    return ResponseModel(data=await docker_service.list_containers_visible(db, current))


@router.get("/containers/options", summary="Container dropdown options (id + name)")
async def container_options(
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    """For the project form to select a container; only returns the name, not exposing image or environment variables."""
    data = await docker_service.list_containers_visible(db, current)
    items = [
        {
            "value": item["name"],
            "label": item["name"],
            "state": item["state"],
            "status": item["status"],
        }
        for item in data.get("items", [])
        if item.get("name")
    ]
    return ResponseModel(data={"containers": items})


@router.get("/containers/{container}/logs", summary="View container logs (non-super only registered containers)")
async def container_logs(
    container: str,
    tail: int = Query(default=200, ge=0, le=5000),
    timestamps: bool = Query(default=False),
    since: int | None = Query(default=None, ge=0, le=4102444800, description="Relative seconds or a Unix timestamp"),
    db: Session = Depends(get_db),
    current=Depends(get_current_admin),
) -> ResponseModel:
    await docker_service.ensure_container_visible(db, current, container)
    data = await docker_service.container_logs(
        container, tail=tail, timestamps=timestamps, since=since
    )
    return ResponseModel(data=data)


@router.post("/containers/run", status_code=201, summary="Run a whitelisted container (super only)")
async def run_container(
    req: DockerRunRequest,
    request: Request,
    db: Session = Depends(get_db),
    current=Depends(require_unrestricted),
) -> ResponseModel:
    data = await docker_service.run_container(
        image=req.image,
        name=req.name,
        command=req.command,
        env=req.env,
        ports=req.ports,
    )
    log_operation(
        db,
        request,
        current,
        target=data.get("id"),
        detail=translate("audit.docker.run", current_locale(), name=data.get('name') or data.get('id'), image=req.image),
    )
    return ResponseModel(message="created", data=data)
