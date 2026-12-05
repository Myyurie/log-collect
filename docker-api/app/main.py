# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""The single entry point for docker-api.

Usage:
    python -m app           # normal start
    python -m app --reload  # hot reload (development only)
"""

import copy
import sys
from pathlib import Path

from fastapi import FastAPI

from app.config import settings
from app.routes import router


def create_app() -> FastAPI:
    app = FastAPI(
        title="LogSentry Docker API Proxy",
        description="Restricted Docker Engine API proxy: container list, container logs, whitelisted image run",
        version="0.1.0",
    )
    app.include_router(router, prefix="/api/v1")

    @app.get("/health", tags=["Ops"], summary="Health check")
    def health() -> dict:
        return {"status": "ok"}

    return app


app = create_app()


def uvicorn_log_config() -> dict:
    """Switch uvicorn's default stderr-writing handlers to stdout.

    When docker-api is collected as "container logs", stdout/stderr map to default level;
    uvicorn's startup lines and exception tracebacks mixed into stderr would pollute that decision.
    Leave stderr for process-level crashes only.
    """
    from uvicorn.config import LOGGING_CONFIG

    config = copy.deepcopy(LOGGING_CONFIG)
    config["handlers"]["default"]["stream"] = "ext://sys.stdout"
    config["handlers"]["access"]["stream"] = "ext://sys.stdout"
    return config


def main() -> None:
    import uvicorn

    log_config = uvicorn_log_config()
    if "--reload" not in sys.argv[1:]:
        uvicorn.run(
            "app.main:app",
            host=settings.docker_api_host,
            port=settings.docker_api_port,
            log_config=log_config,
        )
        return

    uvicorn.run(
        "app.main:app",
        host=settings.docker_api_host,
        port=settings.docker_api_port,
        log_config=log_config,
        reload=True,
        reload_dirs=[str(Path(__file__).resolve().parent)],
    )


if __name__ == "__main__":
    main()
