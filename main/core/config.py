# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""The single global source of configuration: environment variables, monitoring rules, alert thresholds, collection paths, and push addresses."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Project root directory (shared base for the app collector process and the web_api service)
BASE_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    """Global project settings; every setting is read from environment variables (.env) first."""

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ---------- Runtime parameters ----------
    app_name: str = "log-sentry"
    log_level: str = "INFO"
    sql_echo: bool = False  # Whether to log all executed SQL to logs/sql.log (including parameters; off by default)

    # ---------- ClickHouse ----------
    clickhouse_host: str = "localhost"
    clickhouse_port: int = 9000  # native protocol port
    clickhouse_user: str = "default"
    clickhouse_password: str = ""
    clickhouse_database: str = "log_sentry"
    clickhouse_pool_size: int = 5
    clickhouse_pool_recycle: int = 3600

    # ---------- Log collection ----------
    # Collection root: each project's logs live under <collect_root>/<project_id>/.
    # The owning project is determined directly by the directory name in the path;
    # no longer relies on root_path prefix matching from the DB.
    # The mapping from host path to this directory inside the container is handled externally (docker run -v).
    collect_root: str = "/app/collection"
    # When a host directory is mounted into a Linux container via Docker Desktop, inotify is not supported,
    # so a polling observer (PollingObserver) is required to receive change events.
    # Collection watch backend: auto = probe event notification first, fall back to polling if unavailable; native = force event-driven;
    # polling = force polling.
    collector_watch_mode: str = "auto"
    collect_poll_interval: float = 1.0  # Polling interval (seconds); only takes effect in polling mode
    file_encoding: str = "utf-8"

    # ---------- compose sync ----------
    # docker-compose file path: web_api rewrites the app's collection mounts for active projects whenever a project is added/edited/deleted.
    # If empty, no sync (off by default for local development); set to /app/compose.yaml when deployed in a container.
    compose_path: str = ""

    # ---------- Classification rules ----------
    classify_rules: dict = Field(default_factory=dict)

    # ---------- Exception analysis thresholds ----------
    error_keywords: list[str] = Field(
        default_factory=lambda: ["error", "exception", "fatal"]
    )

    # ---------- LLM calls ----------
    # Per-request read timeout (seconds) for model calls. Reasoner models can be slow; keep this above
    # typical gateway limits so a single slow request does not get killed.
    llm_request_timeout: int = 180
    # Max tokens the model may generate per call. Reasoning models count thinking tokens toward this
    # budget too, so it must leave room for both reasoning and the final body (too small -> "truncated").
    llm_max_tokens: int = 16384

    # ---------- Alert notifications ----------
    notification_poll_interval: int = 30  # Polling interval of the notification detection thread (seconds)
    notification_send_timeout: int = 30  # Channel send timeout (seconds)
    notification_max_errors_per_message: int = 20  # Max number of error types shown per aggregated notification
    # Language of alert notification content (title/body). Background thread has no request
    # context, so it uses this fixed locale: "zh-CN" or "en".
    notification_locale: str = "zh-CN"

    # ---------- web_api (admin platform API) ----------
    # The JWT signing key is not part of this config: web_api/service/security.py generates it
    # automatically when the key file is missing (local .jwt_secret / container JWT_SECRET_KEY_FILE); see that module.
    jwt_algorithm: str = "HS256"
    jwt_access_expire_minutes: int = 30  # access token lifetime (minutes)
    jwt_refresh_expire_days: int = 7  # refresh token lifetime (days)
    login_fail_threshold: int = 5  # Number of login failures within the time window that locks the account
    login_lock_minutes: int = 15  # Login failure counting time window = lock duration (minutes)
    web_api_host: str = "0.0.0.0"
    web_api_port: int = 8000

    # ---------- Docker proxy ----------
    # Restricted Docker API proxy (docker-api module). Empty URL = container log collection disabled.
    # In container: http://docker-api:2375; local development: http://127.0.0.1:2375
    docker_api_url: str = ""
    docker_api_token: str = ""
    # token file: generated and written to the shared volume on docker-api's first startup; this service is read-only.
    # Priority: file content > docker_api_token environment variable (the latter is kept for local development).
    docker_api_token_file: str = ""
    docker_api_timeout: int = 30  # Proxy request timeout (seconds)
    # Upper limit of a single follow connection (seconds). docker-api ends the stream upon reaching the limit,
    # and the collector reconnects accordingly; reconnection resumes reading from a nanosecond cursor, so no data is lost.
    container_follow_seconds: int = 300
    # Container collection batch size: how many lines to accumulate before writing to the DB
    container_batch_size: int = 500
    # Container collection flush interval (seconds): ensures logs are written to the DB in time even when the follow stream is sparse
    container_flush_interval: float = 2.0

    @property
    def resolved_docker_api_token(self) -> str:
        """The effective docker-api token: file first, then environment variable."""
        if self.docker_api_token_file:
            try:
                with open(self.docker_api_token_file, encoding="utf-8") as f:
                    content = f.read().strip()
                if content:
                    return content
            except OSError:
                pass
        return self.docker_api_token

    @property
    def clickhouse_url(self) -> str:
        """ClickHouse connection URL (native protocol)."""
        return (
            f"clickhouse+native://{self.clickhouse_user}:{self.clickhouse_password}"
            f"@{self.clickhouse_host}:{self.clickhouse_port}/{self.clickhouse_database}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
