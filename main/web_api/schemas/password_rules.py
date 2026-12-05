# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Password complexity validation: at least 8 characters, must contain both letters and digits.

The frontend performs the same validation on all forms; this is the backend's last line of defense.
"""

import re

MIN_PASSWORD_LEN = 8

_HAS_LETTER = re.compile(r"[A-Za-z]")
_HAS_DIGIT = re.compile(r"[0-9]")


def password_problem(password: str) -> str | None:
    """Return the reason key when not meeting the requirement; return None when it does.

    - password.weak.too_short: length insufficient
    - password.weak.need_letter_digit: missing letter or missing digit
    """
    if len(password) < MIN_PASSWORD_LEN:
        return "password.weak.too_short"
    if not (_HAS_LETTER.search(password) and _HAS_DIGIT.search(password)):
        return "password.weak.need_letter_digit"
    return None
