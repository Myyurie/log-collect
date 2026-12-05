# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Reset the super administrator password inside the container.

Usage (run from the host docker/ directory):

    docker compose exec web_api python -m web_api.reset_super_password

The command prompts interactively for a new password (at least 8 characters, must combine letters and digits),
resets the current super administrator password, and immediately invalidates all issued tokens for that account.
On success it prints the current super administrator account.
"""

import getpass
import sys

from clickhouse_driver.errors import Error as ClickHouseError

from consts.permission_const import ROLE_SUPER
from core.config import settings
from core.database import get_db
from models.admin import Admin

from web_api.crud.admin_crud import admin_crud
from web_api.crud.session_crud import session_crud
from web_api.schemas.password_rules import MIN_PASSWORD_LEN, password_problem
from web_api.service import security

_WEAK_MESSAGES = {
    "password.weak.too_short": f"Password must be at least {MIN_PASSWORD_LEN} characters",
    "password.weak.need_letter_digit": "Password must contain both letters and digits",
}


def _prompt_password() -> str:
    while True:
        password = getpass.getpass("Enter new super admin password: ")
        if password != password.strip():
            print("Password must not have leading or trailing spaces", file=sys.stderr)
            continue
        problem = password_problem(password)
        if problem:
            print(_WEAK_MESSAGES.get(problem, "Password does not meet requirements"), file=sys.stderr)
            continue
        confirm = getpass.getpass("Re-enter new password: ")
        if password != confirm:
            print("Passwords do not match, please retry", file=sys.stderr)
            continue
        return password


def _find_super(db) -> Admin | None:
    admins, _ = admin_crud.list(db, skip=0, limit=100000)
    supers = [a for a in admins if a.role == ROLE_SUPER]
    # Prefer resetting an enabled super admin; if all are disabled, fall back to the first super admin and re-enable them
    for admin in supers:
        if admin.enabled:
            return admin
    return supers[0] if supers else None


def main() -> int:
    password = _prompt_password()
    try:
        with get_db() as db:
            admin = _find_super(db)
            if admin is None:
                print(
                    "No super administrator account found. Open the web console to complete first-time setup, "
                    "or use the setup API to create one.",
                    file=sys.stderr,
                )
                return 1
            changes: dict = {"password_hash": security.hash_password(password)}
            if not admin.enabled:
                changes["enabled"] = 1
            admin = admin_crud.update(db, admin, changes)
            admin = admin_crud.revoke_all_tokens(db, admin)
            # Rotating the refresh token re-issues it based on the current token_version; +1 alone cannot block old refresh tokens,
            # so revoke all active sessions of this account as well, achieving a true "reset means logout".
            session_crud.revoke_all_of_admin(db, admin.id)
            print(f"Password reset. Current super admin account: {admin.username}")
            print("All login credentials issued to this account are now invalid; please sign in again.")
    except ClickHouseError as exc:
        print(f"Failed to connect to ClickHouse: {exc}", file=sys.stderr)
        print(
            f"(host={settings.clickhouse_host} port={settings.clickhouse_port} "
            f"database={settings.clickhouse_database})",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
