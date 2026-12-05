# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""api_key encryption: Fernet (AES-128-CBC + HMAC-SHA256).

The key (certificate) lives in a file, not in the database or the image:
- The path is specified by LLM_KEY_FILE, defaulting to /run/logsentry/llm_key (shared volume)
- If the file doesn't exist, it is generated and written to disk automatically (same approach as the docker-api token)
- For local development without a mounted volume, it falls back to .llm_key in the project root

Design trade-offs
-----------------
- Encryption guarantees "plaintext is unobtainable if the database leaks". If the key file leaks, all is lost,
  so the key must be stored separately from the database and backed up separately.
- Losing the key = all stored api_keys can no longer be decrypted. The provider keys need to be re-entered;
  other data is unaffected.
- The plaintext key cannot be derived from the ciphertext cache, so it must be decrypted on every read — a single
  AES decryption is microsecond-level, and provider configs are read very infrequently, so no cache is used.
"""

import os
import threading
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

from core.config import BASE_DIR
from utils.logger import get_logger

logger = get_logger("llm_crypto")

# Default path in the shared volume; fall back to the project root for local development without a mounted volume
DEFAULT_KEY_FILE = "/run/logsentry/llm_key"
LOCAL_KEY_FILE = BASE_DIR / ".llm_key"

# Fernet ciphertext prefix: all encrypted values start with this marker, used to distinguish "new ciphertext" from "legacy plaintext"
CIPHER_PREFIX = "enc:v1:"

_lock = threading.Lock()
_cipher_cache: Fernet | None = None


def _key_path() -> Path:
    """Key file path. Reads the shared volume in the container; falls back to the project root locally."""
    configured = os.getenv("LLM_KEY_FILE", "").strip()
    if configured:
        return Path(configured)
    if Path(DEFAULT_KEY_FILE).parent.is_dir():
        return Path(DEFAULT_KEY_FILE)
    return LOCAL_KEY_FILE


def _load_or_create_key(path: Path) -> bytes:
    """Read the key; if it doesn't exist, generate and atomically write one. Returns the Fernet key bytes."""
    try:
        raw = path.read_bytes().strip()
        if raw:
            return raw
    except OSError:
        pass

    key = Fernet.generate_key()
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_bytes(key)
        os.replace(tmp, path)
        # The file inside the container is readable only by root; on the host it's 600
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
        logger.info("llm key generated: %s", path)
        return key
    except OSError as exc:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise RuntimeError(
            f"Cannot create LLM key file {path}: {exc}. "
            "Ensure the mount is writable, or set LLM_KEY_FILE to a writable path."
        ) from exc


def _cipher() -> Fernet:
    """Process-level singleton. The key is loaded only on first use."""
    global _cipher_cache
    if _cipher_cache is not None:
        return _cipher_cache
    with _lock:
        if _cipher_cache is None:
            _cipher_cache = Fernet(_load_or_create_key(_key_path()))
        return _cipher_cache


def encrypt(plain: str) -> str:
    """Plaintext -> `enc:v1:<token>`. An empty string is returned as-is, producing no meaningless ciphertext."""
    if not plain:
        return ""
    token = _cipher().encrypt(plain.encode("utf-8")).decode("ascii")
    return CIPHER_PREFIX + token


def decrypt(value: str) -> str:
    """Ciphertext -> plaintext.

    Values without the `enc:v1:` prefix are returned as-is as legacy plaintext (for compatibility with unencrypted old rows).
    If the prefix is present but decryption fails (key changed / ciphertext corrupted), ValueError is raised,
    and the caller decides whether to report an error or treat it as "needs re-entry".
    """
    if not value:
        return ""
    if not value.startswith(CIPHER_PREFIX):
        return value
    token = value[len(CIPHER_PREFIX):]
    try:
        return _cipher().decrypt(token.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError) as exc:
        raise ValueError("api_key decryption failed (the key file may have changed)") from exc


def is_encrypted(value: str) -> bool:
    """Whether this is already ciphertext produced by this module. Used to decide whether legacy plaintext needs migration."""
    return bool(value) and value.startswith(CIPHER_PREFIX)


def mask(plain: str) -> str:
    """Mask shown to the frontend: keep the first 4 and last 4, fixed length in the middle."""
    if not plain:
        return ""
    if len(plain) <= 12:
        return "*" * len(plain)
    return f"{plain[:4]}{'*' * 8}{plain[-4:]}"


def new_key_if_missing(path: Path | None = None) -> bool:
    """Ensure the key file exists. Returns True if a new key was generated this time."""
    target = path or _key_path()
    existed = target.exists() and target.stat().st_size > 0
    _load_or_create_key(target)
    return not existed


__all__ = [
    "CIPHER_PREFIX",
    "decrypt",
    "encrypt",
    "is_encrypted",
    "mask",
    "new_key_if_missing",
]
