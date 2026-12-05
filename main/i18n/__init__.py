# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""i18n: multilingual support for user-visible messages."""

from i18n.catalog import LOCALES, DEFAULT_LOCALE, translate
from i18n.context import current_locale, reset_locale, set_locale, set_locale_from_header

__all__ = [
    "LOCALES",
    "DEFAULT_LOCALE",
    "translate",
    "current_locale",
    "reset_locale",
    "set_locale",
    "set_locale_from_header",
]
