"""The one place the API reads the clock. A dependency, so tests override it with a fixed "now"."""

from datetime import UTC, datetime


def utc_now() -> datetime:
    return datetime.now(UTC)
