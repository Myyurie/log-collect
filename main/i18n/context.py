# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Request locale context: parsed from Accept-Language and stored in a contextvar.

Uses a contextvar instead of stashing in request.state via middleware:
when the service layer raises an exception, the exception handler has no access to the request object
and can only get the locale from the context.
"""

from contextvars import ContextVar

from i18n.catalog import DEFAULT_LOCALE, normalize_locale

_locale: ContextVar[str] = ContextVar("locale", default=DEFAULT_LOCALE)


def current_locale() -> str:
    return _locale.get()


def set_locale_from_header(header: str | None) -> str:
    locale = normalize_locale(header)
    _locale.set(locale)
    return locale


def set_locale(locale: str | None) -> str:
    """Explicitly set the current context locale: background threads carry it over from the originating request to avoid falling back to the default."""
    resolved = normalize_locale(locale)
    _locale.set(resolved)
    return resolved


def reset_locale() -> None:
    _locale.set(DEFAULT_LOCALE)
