# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""docker-api config: single source of configuration (env vars / .env)."""

import os
import secrets
from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[1]

# Where the generated token is persisted: a shared volume under compose; app / web_api mount the same path read-only.
# Left empty when running locally (without volumes), degrading to "use whatever the env vars provide".
DEFAULT_TOKEN_FILE = "/run/logsentry/api_token"
_TOKEN_BYTES = 32  # token_urlsafe(32) ≈ 43 chars, 256-bit entropy


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # By default read .env in this service directory (API_TOKEN in docker/.env is injected via env vars by compose)
        env_file=os.getenv("DOCKER_API_ENV_FILE", str(BASE_DIR / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ---------- Docker connection ----------
    # Host socket mounted into the container: Linux containers on Docker Desktop use this path too
    docker_socket: str = "/var/run/docker.sock"

    # ---------- Listening ----------
    docker_api_host: str = "0.0.0.0"
    docker_api_port: int = 2375

    # ---------- Auth ----------
    # Static Bearer token. If empty and anonymous access is not explicitly allowed, refuse to start (fail-closed).
    # Priority: value in token_file > API_TOKEN / DOCKER_API_TOKEN env vars.
    # On first start, if token_file doesn't exist, this service generates and writes it,
    # and other containers read from the same path, requiring no manual configuration.
    api_token: str = ""
    docker_api_token: str = ""
    api_token_file: str = DEFAULT_TOKEN_FILE
    docker_allow_anonymous: bool = False

    # ---------- docker run allowlist ----------
    # Comma-separated full image names, exact match (`nginx` equals `nginx:latest`).
    # When empty, the run endpoint is disabled entirely.
    docker_allowed_images: str = ""
    # Docker network that containers created through the proxy join
    docker_run_network: str = "bridge"

    # ---------- Log endpoint limits ----------
    docker_max_log_tail: int = 5000  # max for the tail parameter (lines)
    docker_max_log_follow_seconds: int = 300  # max seconds for a single connection when follow=true

    @property
    def bearer_token(self) -> str:
        """The effective token: file first, then env vars."""
        from_file = _read_token_file(self.api_token_file)
        return from_file or self.api_token or self.docker_api_token

    @property
    def allowed_image_set(self) -> set[str]:
        return {
            normalize_image(item)
            for item in self.docker_allowed_images.split(",")
            if item.strip()
        }

    @model_validator(mode="after")
    def _check_auth(self) -> "Settings":
        if self.docker_allow_anonymous:
            return self
        if not self.bearer_token:
            # Nothing on disk and no env var given: generate one and write it to the shared volume,
            # so other services read from the same file on startup and skip manual token setup.
            generated = secrets.token_urlsafe(_TOKEN_BYTES)
            if _write_token_file(self.api_token_file, generated):
                return self
            raise ValueError(
                "DOCKER_API_TOKEN is not set and the token file cannot be written "
                f"{self.api_token_file}. To allow anonymous access, explicitly set DOCKER_ALLOW_ANONYMOUS=true"
            )
        return self


def _read_token_file(path: str) -> str:
    """Read the token file. Returns an empty string on missing / empty / unreadable."""
    if not path:
        return ""
    try:
        with open(path, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def _write_token_file(path: str, token: str) -> bool:
    """Atomically write the token file; returns whether it succeeded.

    Writes a temp file then renames: on concurrent startup the reader sees either the old content
    or the complete new content, never a half-written string. Cross-process rename is atomic on the same mount.
    Returns False if the directory is missing or read-only (common in local dev); the caller decides whether to fail and exit.
    """
    if not path:
        return False
    target = Path(path)
    tmp = target.with_name(f".{target.name}.{os.getpid()}.tmp")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(token)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, target)
        return True
    except OSError:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        return False


def normalize_image(ref: str) -> str:
    """Normalize an image reference: append `:latest` when no tag; keep digests as-is; lowercase."""
    ref = ref.strip().lower()
    if not ref:
        return ref
    last = ref.rsplit("/", 1)[-1]
    if "@" in last:
        return ref
    if ":" not in last:
        return f"{ref}:latest"
    return ref


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
