# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Three restricted endpoints.

Permission boundaries:
- Read-only endpoints (list / logs) are available to any caller holding the token
- The run endpoint requires the image to match the allowlist and only accepts fields other than volumes/privileged/host network
- The proxy only forwards these fixed paths and offers no arbitrary URL passthrough, exec, mounts, image pulls, etc.
"""

import asyncio
import codecs
import logging
import re

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse

from app.config import normalize_image, settings
from app.docker_client import create_client, error_message
from app.schemas import ContainerRunRequest, ResponseModel
from app.security import require_token

logger = logging.getLogger("docker_api")

router = APIRouter(tags=["docker"])

# Container reference: name or id, constrained by a regex to avoid splicing arbitrary strings into upstream paths
_CONTAINER_REF = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}$")


def _unreachable(exc: Exception) -> HTTPException:
    return HTTPException(status_code=502, detail=f"Failed to connect to Docker: {exc}")


def _upstream_error(resp: httpx.Response) -> HTTPException:
    message = error_message(resp)
    if resp.status_code == 404:
        return HTTPException(status_code=404, detail=message)
    if resp.status_code == 409:
        return HTTPException(status_code=409, detail=message)
    if resp.status_code == 400:
        return HTTPException(status_code=400, detail=message)
    return HTTPException(status_code=502, detail=f"Docker returned {resp.status_code}: {message}")


@router.get("/containers", summary="List all containers (incl. stopped)")
async def list_containers(_: None = Depends(require_token)) -> ResponseModel:
    async with create_client() as client:
        try:
            resp = await client.get("/containers/json", params={"all": "true"})
        except httpx.HTTPError as exc:
            raise _unreachable(exc) from exc
    if resp.status_code != 200:
        raise _upstream_error(resp)

    containers = [
        {
            "id": item.get("Id"),
            "name": (item.get("Names") or ["/"])[0].lstrip("/"),
            "names": [name.lstrip("/") for name in item.get("Names") or []],
            "image": item.get("Image"),
            "image_id": item.get("ImageID"),
            "state": item.get("State"),
            "status": item.get("Status"),
            "created": item.get("Created"),
            "ports": item.get("Ports") or [],
            "labels": item.get("Labels") or {},
        }
        for item in resp.json()
    ]
    return ResponseModel(data={"total": len(containers), "items": containers})


@router.get("/containers/{container}/logs", summary="View container logs (docker logs)")
async def container_logs(
    container: str,
    # tail=0 is valid: Docker semantics are "don't backfill history, only follow". This is exactly
    # the value when the collector does its first collection with init_load_max=0, so it can't be rejected with ge=1.
    tail: int = Query(default=200, ge=0, le=settings.docker_max_log_tail),
    follow: bool = Query(default=False),
    timestamps: bool = Query(default=False),
    since: str | None = Query(
        default=None,
        pattern=r"^(?:\d+|\d+\.\d{1,9})$",
        description="Unix seconds, up to 9 fractional digits (nanosecond precision, closed interval)",
    ),
    _: None = Depends(require_token),
):
    if not _CONTAINER_REF.match(container):
        raise HTTPException(status_code=400, detail="Invalid container name or id")

    params: dict[str, str] = {"stdout": "true", "stderr": "true", "tail": str(tail)}
    if follow:
        params["follow"] = "true"
    if timestamps:
        params["timestamps"] = "true"
    if since is not None:
        params["since"] = since

    # Upstream read_timeout is slightly shorter than this follow's total duration:
    # when idle, httpx raises ReadTimeout (swallowed by the except inside the stream, finishing normally),
    # and the duration cap is controlled by the deadline below. If they were equal there'd be a race where
    # "the deadline hasn't arrived but the connection is cut by read timeout first".
    client = create_client(read_timeout=settings.docker_max_log_follow_seconds - 10)
    try:
        request = client.build_request("GET", f"/containers/{container}/logs", params=params)
        upstream = await client.send(request, stream=True)
    except httpx.HTTPError as exc:
        await client.aclose()
        raise HTTPException(status_code=502, detail=f"Failed to connect to Docker: {exc}") from exc

    if upstream.status_code != 200:
        await upstream.aread()
        error = _upstream_error(upstream)
        await upstream.aclose()
        await client.aclose()
        raise error

    if not follow:
        try:
            body = await upstream.aread()
        finally:
            await upstream.aclose()
            await client.aclose()
        lines = _demux_lines(body)
        return ResponseModel(
            data={
                "container": container,
                "tail": tail,
                "logs": "".join(line for _, line in lines),
                # Per-line stream-tagged version; the collector uses this to distinguish stdout/stderr
                "lines": [{"stream": stream_type, "line": line} for stream_type, line in lines],
            }
        )

    async def stream():
        loop = asyncio.get_running_loop()
        deadline = loop.time() + settings.docker_max_log_follow_seconds
        buffer = bytearray()
        # stdout / stderr / stdin each need their own incremental decoder and half-line buffer:
        # frames from different streams arrive interleaved, and sharing one decoder garbles multi-byte chars when split
        decoders = {t: codecs.getincrementaldecoder("utf-8")("replace") for t in (0, 1, 2)}
        partial = {0: "", 1: "", 2: ""}
        try:
            async for chunk in upstream.aiter_bytes():
                if loop.time() > deadline:
                    break
                buffer.extend(chunk)
                for stream_type, payload in _demux_frames(buffer):
                    text = decoders[stream_type].decode(payload)
                    if not text:
                        continue
                    partial[stream_type] += text
                    while "\n" in partial[stream_type]:
                        line, _, partial[stream_type] = partial[stream_type].partition("\n")
                        # Each line is prefixed with "@@<stream type>@@": 1=stdout 2=stderr 0=stdin
                        yield f"@@{stream_type}@@{line}\n"
        except httpx.ReadTimeout:
            # Upstream read_timeout elapsed (container has had no new logs for a long time): this is a normal end,
            # not an error. It must be swallowed; otherwise the exception escaping the generator makes Starlette
            # drop the connection without sending the chunked end block, and the collector gets RemoteProtocolError.
            logger.info("log follow idle timeout, closing stream cleanly")
        finally:
            # Stream ending (duration cap reached or idle timeout): flush the residual half-lines of each stream
            for stream_type, text in partial.items():
                if text:
                    yield f"@@{stream_type}@@{text}\n"
            await upstream.aclose()
            await client.aclose()

    return StreamingResponse(stream(), media_type="text/plain; charset=utf-8")


def _demux_lines(raw: bytes) -> list[tuple[int, str]]:
    """Non-streaming: strip frame headers and split lines, returning [(stream type, single-line text)]. 1=stdout 2=stderr 0=stdin."""
    if not raw:
        return []
    if len(raw) < 8 or raw[0] not in (0, 1, 2):
        return _split_lines(1, raw.decode("utf-8", errors="replace"))
    lines: list[tuple[int, str]] = []
    index = 0
    while index + 8 <= len(raw):
        stream_type = raw[index]
        size = int.from_bytes(raw[index + 4 : index + 8], "big")
        start = index + 8
        if start + size > len(raw):
            break
        lines.extend(
            _split_lines(stream_type, raw[start : start + size].decode("utf-8", errors="replace"))
        )
        index = start + size
    if index != len(raw):
        return _split_lines(1, raw.decode("utf-8", errors="replace"))
    return lines


def _split_lines(stream_type: int, text: str) -> list[tuple[int, str]]:
    return [(stream_type, line) for line in text.splitlines() if line.strip()]


def _demux_frames(buffer: bytearray) -> list[tuple[int, bytes]]:
    """Streaming: return the currently complete [(stream type, body)] of this batch, leaving incomplete frames in buffer.

    Docker logs are an 8-byte header (1 byte stream type + 3 bytes padding + 4 bytes big-endian length) + body.
    TTY containers have no frame header; when it can't be recognized, the whole chunk is returned as stdout.
    """
    if not buffer:
        return []
    if buffer[0] not in (0, 1, 2):
        output = [(1, bytes(buffer))]
        buffer.clear()
        return output

    frames: list[tuple[int, bytes]] = []
    index = 0
    while index + 8 <= len(buffer):
        stream_type = buffer[index]
        size = int.from_bytes(buffer[index + 4 : index + 8], "big")
        start = index + 8
        end = start + size
        if end > len(buffer):
            break
        frames.append((stream_type, bytes(buffer[start:end])))
        index = end
    del buffer[:index]
    return frames


@router.post("/containers/run", status_code=201, summary="Run a whitelisted container")
async def run_container(
    req: ContainerRunRequest,
    _: None = Depends(require_token),
) -> ResponseModel:
    allowed = settings.allowed_image_set
    image = normalize_image(req.image)
    if not allowed:
        raise HTTPException(status_code=403, detail="Image allowlist not configured; run endpoint unavailable")
    if image not in allowed:
        raise HTTPException(
            status_code=403,
            detail=f"Image {image} is not in the allowlist; allowed: {', '.join(sorted(allowed))}",
        )

    exposed: dict[str, dict] = {}
    port_bindings: dict[str, list[dict]] = {}
    for spec, host_port in req.ports.items():
        port, _, proto = spec.partition("/")
        proto = proto or "tcp"
        key = f"{port}/{proto}"
        exposed[key] = {}
        port_bindings[key] = [{"HostPort": str(host_port)}]

    body = {
        "Image": image,
        "Env": [f"{key}={value}" for key, value in req.env.items()],
        "Cmd": req.command,
        "ExposedPorts": exposed,
        "HostConfig": {
            "PortBindings": port_bindings,
            "NetworkMode": settings.docker_run_network,
            # Explicitly suppress dangerous items like privileged / auto port allocation, so they aren't forwarded even if stuffed into the request body
            "Privileged": False,
            "PublishAllPorts": False,
        },
    }

    params = {"name": req.name} if req.name else {}
    try:
        async with create_client() as client:
            resp = await client.post("/containers/create", params=params, json=body)
            if resp.status_code != 201:
                raise _upstream_error(resp)
            created = resp.json()
            container_id = created.get("Id", "")

            start = await client.post(f"/containers/{container_id}/start")
            if start.status_code not in (204, 304):
                message = error_message(start)
                # On start failure, don't leave a half-dead container behind
                await client.delete(f"/containers/{container_id}", params={"force": "true"})
                raise HTTPException(status_code=502, detail=f"Container created but failed to start: {message}")

            detail = await client.get(f"/containers/{container_id}/json")
    except httpx.HTTPError as exc:
        raise _unreachable(exc) from exc

    name = req.name
    if detail.status_code == 200:
        name = detail.json().get("Name", "").lstrip("/") or name

    return ResponseModel(
        message="created",
        data={
            "id": container_id,
            "name": name,
            "image": image,
            "warnings": created.get("Warnings") or [],
        },
    )
