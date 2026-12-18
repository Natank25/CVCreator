from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from src.models._parsing import require, to_date_str, to_str, to_str_dict, to_str_list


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
    highlights: List[str] = field(default_factory=list)  # optional bullet points
    duration_weeks: Optional[int] = None  # time spent, stored in weeks

    def to_dict(self) -> Dict[str, object]:
        """Convert the project to a dictionary for serialization."""
        result: Dict[str, object] = {
            "title": self.title,
            "description": self.description,
        }
        if self.highlights:
            result["highlights"] = self.highlights
        result.update({
            "technologies": self.technologies,
            "tags": self.tags,
            "start_date": self.start_date,
        })
        if self.end_date is not None:
            result["end_date"] = self.end_date
        if self.links:
            result["links"] = self.links
        if self.project_type:
            result["project_type"] = self.project_type
        if self.member_count is not None:
            result["member_count"] = self.member_count
        if self.duration_weeks is not None:
            result["duration_weeks"] = self.duration_weeks
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "Project":
        """Create a Project instance from a dictionary."""
        return cls(
            title=str(require(data, "title", "Project")),
            description=str(require(data, "description", "Project")),
            highlights=to_str_list(data.get("highlights")),
            technologies=to_str_list(data.get("technologies")),
            tags=to_str_list(data.get("tags")),
            start_date=to_date_str(data.get("start_date")),
            end_date=to_date_str(data["end_date"]) if data.get("end_date") else None,
            links=to_str_dict(data.get("links")),
            project_type=to_str(data.get("project_type")),
            member_count=_to_optional_int(data.get("member_count"), "member_count"),
            duration_weeks=_to_optional_int(data.get("duration_weeks"), "duration_weeks"),
        )


def _to_optional_int(value: object, field_name: str) -> Optional[int]:
    """Convert an optional YAML integer to an optional integer."""
    if value is None or value == "":
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"Project {field_name} must be an integer")
    return value
