"""Helpers shared by the model ``from_dict`` constructors."""

from __future__ import annotations

from typing import Dict, List, Mapping

from src.utils.dates import normalize_date_value


def require(data: Mapping[str, object], key: str, entity: str) -> object:
    """Return a required value, raising a readable error if it is missing."""
    if not isinstance(data, Mapping):
        raise ValueError(f"{entity}: expected a mapping, got {type(data).__name__}")
    value = data.get(key)
    if value is None:
        raise ValueError(f"{entity}: missing required field '{key}'")
    return value


def to_str(value: object) -> str:
    """Convert an optional scalar to a string, mapping None to ''."""
    return "" if value is None else str(value)


def to_date_str(value: object) -> str:
    """Convert an optional YAML date value to its stored string form."""
    return normalize_date_value(value)


def to_str_list(value: object) -> List[str]:
    """Convert a value to a list of strings."""
    if isinstance(value, list):
        return [str(item) for item in value if item is not None]
    if isinstance(value, str):
        return [value] if value else []
    return []


def to_str_dict(value: object) -> Dict[str, str]:
    """Convert a value to a dict of strings."""
    if isinstance(value, dict):
        return {str(k): to_str(v) for k, v in value.items()}
    return {}
