# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""The sole entry point of web_api: FastAPI application assembly + uvicorn startup.

Usage:
    python -m web_api.main           # Normal startup
    python -m web_api.main --reload  # Hot-reload startup (auto restart on code change, dev only)
"""

import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from core.database import init_db
from i18n import current_locale, set_locale_from_header, translate
from i18n.context import reset_locale
from utils.logger import get_logger

from web_api.api.v1.router import router as v1_router
from web_api.utils.errors import WebAPIError

logger = get_logger("web_api", filename="web_api.log")


def _render(exc: WebAPIError) -> str:
    """Exception message may already be text, or a message key; keys are rendered per current request language."""
    if not exc.is_key:
        return exc.message
    return translate(exc.message, current_locale(), **exc.params)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize the database and JWT secret on startup, and start the log cleanup thread. Placed in lifespan rather than main(),
    so that the --reload child process also executes it (main() is imported, not executed, in the child process)."""
    from web_api.service.security import jwt_secret
    from web_api.service.log_cleanup import start_cleanup_thread

    jwt_secret()  # Parse/generate at startup: fail-fast if the directory is not writable, rather than crashing on the first request
    init_db()
    cleanup_stop = start_cleanup_thread()
    try:
        yield
    finally:
        cleanup_stop.set()


def create_app() -> FastAPI:
    app = FastAPI(
        title="LogExpose Web API",
        description="LogSentry admin API",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.include_router(v1_router, prefix="/api/v1")

    @app.middleware("http")
    async def locale_middleware(request: Request, call_next):
        """Set request language based on Accept-Language; exception handlers render text accordingly.

        Starlette pushes sync routes into the anyio thread pool, which copies the current context,
        so the contextvar is carried over correctly; async routes already share the same context.
        """
        set_locale_from_header(request.headers.get("accept-language"))
        try:
            return await call_next(request)
        finally:
            reset_locale()

    @app.get("/health", tags=["Ops"], summary="Health check")
    def health() -> dict:
        return {"status": "ok"}

    @app.exception_handler(WebAPIError)
    async def webapi_error_handler(_: Request, exc: WebAPIError) -> JSONResponse:
        """Business exception -> unified response structure (text rendered per request language)."""
        return JSONResponse(
            status_code=_http_status(exc.code),
            content={
                "code": exc.code,
                "message": _render(exc),
                "data": None,
                # Set to true when the AI provider is missing; the frontend uses this to show a "go to configuration" confirm dialog
                "provider_missing": _is_provider_missing(exc),
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        _: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """Parameter validation failed -> unified response structure (caller error, not logged).

        In Pydantic v2's errors(), when a model_validator / field_validator raises a ValueError,
        ctx holds the exception object itself, which cannot be JSON-serialized directly—keep only serializable keys.
        """
        errors = [
            {k: v for k, v in err.items() if k in ("type", "loc", "msg", "input")}
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content={
                "code": 422,
                "message": translate("error.validation.failed", current_locale()),
                "data": errors,
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        """Catch-all: uncaught program errors (type errors, division by zero, etc.) -> 500 unified response, full stack trace logged to logs/web_api.log.

        Business exceptions (WebAPIError) and parameter validation failures do not pass through this handler and are not logged—
        only unexpected errors such as "the program itself crashed" are worth looking at stack traces for.
        """
        logger.error(
            "Unhandled exception %s %s: %s",
            request.method,
            request.url.path,
            exc,
            exc_info=True,
        )
        return JSONResponse(
            status_code=500,
            content={
                "code": 500,
                "message": translate("error.internal", current_locale()),
                "data": None,
            },
        )

    return app


def _http_status(code: int) -> int:
    if code in (401, 403, 404):
        return code
    return 400


# These message keys indicate "no usable AI provider"; the frontend uses this to guide the user to the config page
_PROVIDER_MISSING_KEYS = ("error.ai.provider_missing", "error.ai.model_missing")


def _is_provider_missing(exc: WebAPIError) -> bool:
    return exc.message in _PROVIDER_MISSING_KEYS


app = create_app()


def main() -> None:
    import uvicorn

    from core.config import settings
    from utils.logger import uvicorn_log_config

    log_config = uvicorn_log_config()
    reload = "--reload" in sys.argv[1:]
    if not reload:
        uvicorn.run(
            "web_api.main:app",
            host=settings.web_api_host,
            port=settings.web_api_port,
            log_config=log_config,
            reload=False,
        )
        return

    # reload_dir is fixed to the project root; otherwise uvicorn guesses the directory from the cwd at startup,
    # which easily misses packages like core/ utils/, so changes to those files would not trigger a restart
    project_root = str(Path(__file__).resolve().parents[1])
    uvicorn.run(
        "web_api.main:app",
        host=settings.web_api_host,
        port=settings.web_api_port,
        log_config=log_config,
        reload=True,
        reload_dirs=[project_root],
        reload_includes=["*.py"],
        reload_excludes=[".venv/*", "logs/*", "test/*"],
    )


if __name__ == "__main__":
    main()
