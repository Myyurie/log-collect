# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Single global entry point: launches the resident process."""

from core.database import init_db
from app.engine.worker import worker
from utils.logger import get_logger

logger = get_logger("main")


def main() -> None:
    logger.info("LogCollect starting ...")
    init_db()
    worker.start()


if __name__ == "__main__":
    main()
