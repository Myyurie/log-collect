# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Migrate llm_provider.api_key from plaintext to ciphertext (one-time maintenance script).

Usage (host docker/ directory):
    docker compose exec web_api python -m web_api.migrate_llm_keys

Idempotent: rows already starting with `enc:v1:` are skipped, safe to run repeatedly.
After migration, unmigrated old rows remain readable (decrypt returns values without the prefix as-is), without affecting production.
"""

from core.database import get_db
from utils.logger import get_logger

from web_api.crud.llm_provider_crud import migrate_plaintext_keys

logger = get_logger("migrate_llm_keys")


def main() -> None:
    with get_db() as db:
        count = migrate_plaintext_keys(db)
    if count:
        logger.info("migrated %d plaintext api_key(s) to encrypted form", count)
    else:
        logger.info("no plaintext api_key found, nothing to do")


if __name__ == "__main__":
    main()
