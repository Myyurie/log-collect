# Copyright 2026 Myyurie (https://github.com/Myyurie)
"""Timezone options: the selectable timezone list for rule engine configuration.

Maintained centrally here; reading log data sources also uses this list as the source of truth,
avoiding the frontend and parsing logic each having their own copy and getting out of sync.
"""

# Common timezones (tzdata names). Ordered by UTC offset from west to east for easy dropdown selection.
TIMEZONE_OPTIONS: list[dict[str, str]] = [
    {"value": "Pacific/Honolulu", "label": "UTC-10:00 Honolulu"},
    {"value": "America/Anchorage", "label": "UTC-09:00 Anchorage"},
    {"value": "America/Los_Angeles", "label": "UTC-08:00 Los Angeles"},
    {"value": "America/Denver", "label": "UTC-07:00 Denver"},
    {"value": "America/Chicago", "label": "UTC-06:00 Chicago"},
    {"value": "America/New_York", "label": "UTC-05:00 New York"},
    {"value": "America/Sao_Paulo", "label": "UTC-03:00 São Paulo"},
    {"value": "UTC", "label": "UTC+00:00 Coordinated Universal Time"},
    {"value": "Europe/London", "label": "UTC+00:00 London"},
    {"value": "Europe/Paris", "label": "UTC+01:00 Paris"},
    {"value": "Europe/Berlin", "label": "UTC+01:00 Berlin"},
    {"value": "Europe/Moscow", "label": "UTC+03:00 Moscow"},
    {"value": "Asia/Dubai", "label": "UTC+04:00 Dubai"},
    {"value": "Asia/Karachi", "label": "UTC+05:00 Karachi"},
    {"value": "Asia/Kolkata", "label": "UTC+05:30 Kolkata"},
    {"value": "Asia/Dhaka", "label": "UTC+06:00 Dhaka"},
    {"value": "Asia/Bangkok", "label": "UTC+07:00 Bangkok"},
    {"value": "Asia/Shanghai", "label": "UTC+08:00 Shanghai"},
    {"value": "Asia/Hong_Kong", "label": "UTC+08:00 Hong Kong"},
    {"value": "Asia/Singapore", "label": "UTC+08:00 Singapore"},
    {"value": "Asia/Tokyo", "label": "UTC+09:00 Tokyo"},
    {"value": "Australia/Sydney", "label": "UTC+10:00 Sydney"},
    {"value": "Pacific/Auckland", "label": "UTC+12:00 Auckland"},
]

# Default timezone: used when a rule doesn't specify one
DEFAULT_TIMEZONE = "Asia/Shanghai"

TIMEZONE_VALUES = {item["value"] for item in TIMEZONE_OPTIONS}


def is_valid_timezone(value: str | None) -> bool:
    return bool(value) and value in TIMEZONE_VALUES
