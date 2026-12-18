from __future__ import annotations

import re
from typing import List, Optional

from src.utils.dates import validate_date_format


def validate_url(url: str) -> bool:
    """Validate that a string is a valid URL.

    Args:
        url: URL string to validate.

    Returns:
        True if the URL appears valid, False otherwise.
    """
    if not url:
        return True  # Empty URLs are allowed
    pattern = r"^https?://"
    return bool(re.match(pattern, url))


def validate_non_empty(value: str, field_name: str = "Value") -> Optional[str]:
    """Validate that a string is not empty.

    Args:
        value: String to validate.
        field_name: Name of the field for error messages.

    Returns:
        Error message if validation fails, None if valid.
    """
    if not value or not value.strip():
        return f"{field_name} cannot be empty"
    return None


def validate_project_title(title: str) -> Optional[str]:
    """Validate a project title.

    Args:
        title: Project title to validate.

    Returns:
        Error message if validation fails, None if valid.
    """
    return validate_non_empty(title, "Project title")


def validate_project_description(description: str) -> Optional[str]:
    """Validate a project description.

    Args:
        description: Project description to validate.

    Returns:
        Error message if validation fails, None if valid.
    """
    return validate_non_empty(description, "Project description")


def validate_member_count(member_count: object) -> Optional[str]:
    """Validate an optional positive project member count."""
    if member_count is None:
        return None
    if isinstance(member_count, bool) or not isinstance(member_count, int) or member_count < 1:
        return "Member count must be a positive integer"
    return None


def validate_duration_weeks(duration_weeks: object) -> Optional[str]:
    """Validate an optional positive project duration in weeks."""
    if duration_weeks is None:
        return None
    if isinstance(duration_weeks, bool) or not isinstance(duration_weeks, int) or duration_weeks < 1:
        return "Duration must be a positive number of weeks"
    return None


def validate_optional_date(value: Optional[str], field_name: str) -> Optional[str]:
    """Validate an optional DD-MM-YYYY or MM-YYYY date.

    Returns:
        Error message if validation fails, None if valid or empty.
    """
    if value and not validate_date_format(value):
        return f"{field_name} must use DD-MM-YYYY or MM-YYYY"
    return None


def validate_tags(tags: List[str]) -> List[str]:
    """Clean and validate a list of tags.

    Supports comma-separated values within individual tags.

    Args:
        tags: List of tags to validate.

    Returns:
        Cleaned list of tags (lowercase, stripped, deduplicated).
    """
    seen: set[str] = set()
    cleaned: List[str] = []
    for tag in tags:
        # Split comma-separated tags
        for part in tag.split(","):
            cleaned_tag = part.strip().lower()
            if cleaned_tag and cleaned_tag not in seen:
                seen.add(cleaned_tag)
                cleaned.append(cleaned_tag)
    return cleaned


def validate_technologies(technologies: List[str]) -> List[str]:
    """Clean and validate a list of technologies.

    Supports comma-separated values within individual entries.

    Args:
        technologies: List of technologies to validate.

    Returns:
        Cleaned list of technologies (stripped, deduplicated).
    """
    seen: set[str] = set()
    cleaned: List[str] = []
    for tech in technologies:
        # Split comma-separated technologies
        for part in tech.split(","):
            cleaned_tech = part.strip()
            if cleaned_tech and cleaned_tech not in seen:
                seen.add(cleaned_tech)
                cleaned.append(cleaned_tech)
    return cleaned
