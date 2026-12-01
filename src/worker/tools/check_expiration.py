"""Tool that classifies a printed expiration date relative to a supplied as-of date."""

import re
from datetime import date as Date, datetime
from typing import Annotated, Literal

from pydantic import Field

EXPIRING_SOON_DAYS = 30


def _parse_date(value: str | None) -> Date | None:
    if not value:
        return None
    text = value.strip()
    try:
        return datetime.fromisoformat(text).date()
    except ValueError:
        pass
    # Printed US dates such as 11.30.2026, 4/30/2027, or 10-8-2026.
    match = re.fullmatch(r"(\d{1,2})[./-](\d{1,2})[./-](\d{4})", text)
    if not match:
        return None
    month, day, year = map(int, match.groups())
    try:
        return Date(year, month, day)
    except ValueError:
        return None


def check_expiration(
    date: Annotated[str | None, Field(description="Expiration date exactly as printed, such as 11.30.2026 or 4/30/2027.")],
    as_of: Annotated[str, Field(description="Date to check against, as an ISO date or datetime supplied by the orchestrator.")],
) -> Literal["valid", "expiring_soon", "expired", "unknown"]:
    """Return whether a license is valid, expiring within 30 days, expired, or unknown."""
    expires = _parse_date(date)
    checked_on = _parse_date(as_of)
    if expires is None or checked_on is None:
        return "unknown"

    days_left = (expires - checked_on).days
    if days_left < 0:
        return "expired"
    if days_left <= EXPIRING_SOON_DAYS:
        return "expiring_soon"
    return "valid"
