from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class Project:
    """Represents a project in the library with metadata for CV generation."""

    title: str
    description: str
    technologies: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    start_date: str = ""
    end_date: Optional[str] = None
    links: Dict[str, str] = field(default_factory=dict)
    project_type: str = ""  # e.g. "personal", "academic"
    member_count: Optional[int] = None

    def to_dict(self) -> Dict[str, object]:
        """Convert the project to a dictionary for serialization."""
        result: Dict[str, object] = {
            "title": self.title,
            "description": self.description,
            "technologies": self.technologies,
            "tags": self.tags,
            "start_date": self.start_date,
        }
        if self.end_date is not None:
            result["end_date"] = self.end_date
        if self.links:
            result["links"] = self.links
        if self.project_type:
            result["project_type"] = self.project_type
        if self.member_count is not None:
            result["member_count"] = self.member_count
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "Project":
        """Create a Project instance from a dictionary."""
        return cls(
            title=str(data["title"]),
            description=str(data["description"]),
            technologies=_to_str_list(data.get("technologies", [])),
            tags=_to_str_list(data.get("tags", [])),
            start_date=str(data.get("start_date", "")),
            end_date=str(data["end_date"]) if data.get("end_date") else None,
            links=_to_str_dict(data.get("links", {})),
            project_type=str(data.get("project_type", "")),
            member_count=_to_optional_int(data.get("member_count")),
        )


def _to_str_list(value: object) -> List[str]:
    """Convert a value to a list of strings."""
    if isinstance(value, list):
        return [str(item) for item in value]
    if isinstance(value, str):
        return [value] if value else []
    return []


def _to_str_dict(value: object) -> Dict[str, str]:
    """Convert a value to a dict of strings."""
    if isinstance(value, dict):
        return {str(k): str(v) for k, v in value.items()}
    return {}


def _to_optional_int(value: object) -> Optional[int]:
    """Convert an optional YAML integer to an optional integer."""
    if value is None or value == "":
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("Project member_count must be an integer")
    return value
