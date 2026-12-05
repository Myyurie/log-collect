# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Global logging utility: unified log format and output (console + file).

app (collector daemon) and web_api (API service) each write their own log file:
callers specify via filename; defaults to app.log when unspecified.
Note: when logger names are dot-hierarchical (e.g. "web_api.db"), child loggers propagate
up to the ancestor logger with a configured handler (e.g. "web_api"); do not call get_logger
to configure handlers at every level.
"""

import copy
import logging
import sys
from logging.handlers import RotatingFileHandler

from core.config import BASE_DIR, settings

LOG_DIR = BASE_DIR / "logs"

_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"


def get_logger(name: str = "log_sentry", filename: str = "app.log") -> logging.Logger:
    """Get a logger with console + rotating-file output.

    name: logger name (dot-hierarchical; child loggers propagate to ancestor handlers)
    filename: log file name (under logs/); the app process uses app.log, web_api uses web_api.log
    """
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(settings.log_level.upper())
    fmt = logging.Formatter(_FORMAT)

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(fmt)
    logger.addHandler(console)

    LOG_DIR.mkdir(exist_ok=True)
    file_handler = RotatingFileHandler(
        LOG_DIR / filename,
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setFormatter(fmt)
    logger.addHandler(file_handler)

    return logger


def uvicorn_log_config() -> dict:
    """uvicorn log config: switch all default stderr-writing handlers to stdout.

    By default uvicorn's `default` handler writes to stderr and `access` to stdout,
    splitting "normal logs" across two streams in containers; the collector's level
    inference that relies on stdout/stderr then becomes distorted. After unifying to
    stdout, stderr only carries process-level crashes (uncaught exceptions, interpreter errors).
    """
    from uvicorn.config import LOGGING_CONFIG

    config = copy.deepcopy(LOGGING_CONFIG)
    config["handlers"]["default"]["stream"] = "ext://sys.stdout"
    config["handlers"]["access"]["stream"] = "ext://sys.stdout"
    return config
