from __future__ import annotations

import re
from datetime import date, datetime
from typing import Optional


def parse_date(date_str: object) -> Optional[datetime]:
    """Parse a date string in DD-MM-YYYY or MM-YYYY format.

    Also handles integer years (e.g., 2024) and date objects, which YAML
    produces for unquoted values such as ``2024`` or ``2024-03-15``.

    Args:
        date_str: Date string to parse, an integer year, or a date object.

    Returns:
        datetime object if valid, None otherwise.
    """
    if not date_str:
        return None
    if isinstance(date_str, datetime):
        return date_str
    if isinstance(date_str, date):
        return datetime(date_str.year, date_str.month, date_str.day)
    if isinstance(date_str, bool):
        return None
    # Handle integer years from YAML (e.g., 2024)
    if isinstance(date_str, int):
        try:
            return datetime(date_str, 1, 1)
        except (ValueError, OverflowError):
            return None
    date_str = str(date_str).strip()
    # Try DD-MM-YYYY
    m = re.match(r"^(\d{2})-(\d{2})-(\d{4})$", date_str)
    if m:
        day, month, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            return datetime(year, month, day)
        except ValueError:
            return None
    # Try MM-YYYY
    m = re.match(r"^(\d{2})-(\d{4})$", date_str)
    if m:
        month, year = int(m.group(1)), int(m.group(2))
        try:
            return datetime(year, month, 1)
        except ValueError:
            return None
    return None


def normalize_date_value(value: object) -> str:
    """Convert a raw YAML date value to the stored string form.

    Date objects (from unquoted ISO dates in YAML) become ``DD-MM-YYYY``;
    ``None`` becomes an empty string; everything else is converted with str().
    """
    if value is None:
        return ""
    if isinstance(value, (date, datetime)):
        return value.strftime("%d-%m-%Y")
    return str(value)


def validate_date_format(date_str: str) -> bool:
    """Validate that a date string matches DD-MM-YYYY or MM-YYYY format.

    Args:
        date_str: Date string to validate.

    Returns:
        True if the format is valid, False otherwise.
    """
    if not date_str:
        return True  # Empty dates are allowed
    return parse_date(date_str) is not None


def format_date_display(date_str: object) -> str:
    """Format a stored date (DD-MM-YYYY or MM-YYYY) for display as MM-YYYY.

    Also handles integer years (e.g., 2024) from YAML configs.

    Args:
        date_str: Date string in DD-MM-YYYY or MM-YYYY format, or an integer year.

    Returns:
        Formatted date string in MM-YYYY format, or original if parsing fails.
    """
    dt = parse_date(date_str)
    if dt is None:
        return str(date_str)
    return dt.strftime("%m-%Y")


def calculate_duration(start_date: object, end_date: object) -> str:
    """Calculate the duration between two dates in French.

    Args:
        start_date: Start date in DD-MM-YYYY or MM-YYYY format.
        end_date: End date in DD-MM-YYYY or MM-YYYY format, or None for ongoing.

    Returns:
        Human-readable duration string in French (e.g., "3 ans et 2 mois", "5 mois").
    """
    if not start_date:
        return ""
    start = parse_date(start_date)
    if start is None:
        return ""

    if end_date:
        end = parse_date(end_date)
        if end is None:
            return ""
    else:
        end = datetime.now()

    # Calculate difference
    years = end.year - start.year
    months = end.month - start.month

    if months < 0:
        years -= 1
        months += 12

    if years < 0:
        return ""

    parts: list[str] = []
    if years > 0:
        parts.append(f"{years} an{'s' if years > 1 else ''}")
    if months > 0:
        parts.append(f"{months} mois")

    if not parts:
        return "Moins d'un mois"

    return " et ".join(parts)
