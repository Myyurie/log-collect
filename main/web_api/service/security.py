# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Security utilities: password hashing (PBKDF2), access/refresh token generation and verification.

access token (JWT): the payload holds only identity and version, **no permission fields**.
Permissions are read fresh from the DB on every request, ensuring permission changes take effect immediately.
    sub = admin_id
    sid = session ID (scheme B, used for single-device logout/rotation)
    ver = admin.token_version at issuance (fallback of scheme A; password change/account disable invalidates all)
    typ = "access"

refresh token: an opaque random string (not JWT); only the sha256 hash is stored in the DB.
"""

import hashlib
import hmac
import os
import secrets
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

import jwt

from core.config import BASE_DIR, settings

# JWT signing key: generated via a key file in local dev; in the container compose injects JWT_SECRET_KEY_FILE
# pointing to /app/state/jwt_secret (container ephemeral layer, not mounted to the host). If the file does not exist it is regenerated;
# restarting swaps the key and all old tokens become invalid—this is expected behavior, and dropping the connection is acceptable.
JWT_SECRET_FILE = BASE_DIR / ".jwt_secret"

_jwt_secret_lock = threading.Lock()
_jwt_secret_cache: str | None = None


def _jwt_secret_path() -> Path:
    configured = os.getenv("JWT_SECRET_KEY_FILE", "").strip()
    return Path(configured) if configured else JWT_SECRET_FILE


def _load_or_create_jwt_secret() -> str:
    """Read the key file; if absent, generate a 32-byte random string, write atomically, chmod 0600."""
    path = _jwt_secret_path()
    try:
        raw = path.read_text(encoding="utf-8").strip()
        if raw:
            return raw
    except OSError:
        pass

    secret = secrets.token_urlsafe(48)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(secret, encoding="utf-8")
        os.replace(tmp, path)
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
        return secret
    except OSError as exc:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise RuntimeError(
            f"Cannot create JWT key file {path}: {exc}. "
            "Ensure the directory is writable, or set JWT_SECRET_KEY_FILE to a writable path."
        ) from exc


def jwt_secret() -> str:
    """Process-level singleton: parse/generate on first use; raise directly on failure (fail-fast at startup)."""
    global _jwt_secret_cache
    if _jwt_secret_cache is not None:
        return _jwt_secret_cache
    with _jwt_secret_lock:
        if _jwt_secret_cache is None:
            _jwt_secret_cache = _load_or_create_jwt_secret()
        return _jwt_secret_cache

_PBKDF2_ITERATIONS = 100_000

TOKEN_TYPE_ACCESS = "access"


def now() -> datetime:
    """Unified current-time value point (convenient for test injection)."""
    return datetime.now()


def hash_password(password: str) -> str:
    """Return a hash string in `pbkdf2_sha256$iterations$salt$hash` format."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), salt.encode(), _PBKDF2_ITERATIONS
    ).hex()
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt}${digest}"


def verify_password(password: str, hashed: str) -> bool:
    try:
        _, iterations, salt, digest = hashed.split("$")
        candidate = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), salt.encode(), int(iterations)
        ).hex()
        return hmac.compare_digest(candidate, digest)
    except (ValueError, AttributeError):
        return False


def create_access_token(admin_id: str, session_id: str, token_version: int) -> tuple[str, int]:
    """Issue an access token, returning (token, validity in seconds). The payload contains no permission fields."""
    expires_seconds = int(timedelta(minutes=settings.jwt_access_expire_minutes).total_seconds())
    payload = {
        "sub": admin_id,
        "sid": session_id,
        "ver": token_version,
        "typ": TOKEN_TYPE_ACCESS,
        "iat": int(time.time()),
        "exp": int(time.time()) + expires_seconds,
    }
    token = jwt.encode(payload, jwt_secret(), algorithm=settings.jwt_algorithm)
    return token, expires_seconds


def decode_access_token(token: str) -> dict:
    """Verify and decode the access token; raise jwt.PyJWTError on failure (converted to 401 by the dependency layer)."""
    payload = jwt.decode(
        token, jwt_secret(), algorithms=[settings.jwt_algorithm]
    )
    if payload.get("typ") != TOKEN_TYPE_ACCESS:
        raise jwt.InvalidTokenError("invalid token type")
    return payload


def constant_time_equals(left: str | None, right: str | None) -> bool:
    """Constant-time comparison: avoids hash comparison being exploited by timing side channels."""
    if not left or not right:
        return False
    return hmac.compare_digest(left, right)


def generate_refresh_token(session_id: str) -> str:
    """Generate an opaque refresh token: `<session_id>.<random string>`.

    Embedding session_id is only so the refresh can point-query the session row (avoiding a full table scan);
    the random string part is the credential itself, and the plaintext is only returned to the client.
    """
    return f"{session_id}.{secrets.token_urlsafe(48)}"


def parse_session_id(refresh_token: str) -> str | None:
    session_id, _, _ = refresh_token.partition(".")
    return session_id or None


def hash_refresh_token(token: str) -> str:
    """Store only the hash in the DB, so even a DB leak cannot be used for impersonation."""
    return hashlib.sha256(token.encode()).hexdigest()


def refresh_expires_at() -> datetime:
    return datetime.now() + timedelta(days=settings.jwt_refresh_expire_days)
