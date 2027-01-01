from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from src.models._parsing import require, to_date_str, to_str, to_str_list


@dataclass
class CVConfig:
    """Configuration for generating a CV."""

    name: str
    template: str = "minimal"
    filter_tags: List[str] = field(default_factory=list)
    selected_projects: List[str] = field(default_factory=list)
    selected_skill_groups: List[str] = field(default_factory=list)
    selected_skills: List[str] = field(default_factory=list)
    selected_technologies: List[str] = field(default_factory=list)
    date_range: Optional[Dict[str, str]] = None
    project_descriptions: Dict[str, str] = field(default_factory=dict)
    # Projects that show their highlights; all others have them hidden.
    detailed_projects: List[str] = field(default_factory=list)
    # Replaces the personal summary on this CV; empty keeps the personal one.
    summary: str = ""

    def to_dict(self) -> Dict[str, object]:
        """Convert to dictionary for serialization."""
        result: Dict[str, object] = {
            "name": self.name,
            "template": self.template,
            "filter_tags": self.filter_tags,
            "selected_projects": self.selected_projects,
            "selected_skill_groups": self.selected_skill_groups,
            "selected_skills": self.selected_skills,
            "selected_technologies": self.selected_technologies,
            "project_descriptions": self.project_descriptions,
            "detailed_projects": self.detailed_projects,
        }
        if self.date_range:
            result["date_range"] = self.date_range
        if self.summary:
            result["summary"] = self.summary
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "CVConfig":
        """Create a CVConfig instance from a dictionary."""
        return cls(
            name=str(require(data, "name", "Config")),
            template=str(data.get("template") or "minimal"),
            filter_tags=to_str_list(data.get("filter_tags")),
            selected_projects=to_str_list(data.get("selected_projects")),
            selected_skill_groups=to_str_list(data.get("selected_skill_groups")),
            selected_skills=to_str_list(data.get("selected_skills")),
            selected_technologies=to_str_list(data.get("selected_technologies")),
            date_range=_parse_date_range(data.get("date_range")),
            project_descriptions=_parse_project_descriptions(
                data.get("project_descriptions")
            ),
            detailed_projects=to_str_list(data.get("detailed_projects")),
            summary=to_str(data.get("summary")),
        )


def _parse_date_range(value: object) -> Optional[Dict[str, str]]:
    """Parse date range from dictionary data."""
    if isinstance(value, dict) and value:
        parsed = {str(k): to_date_str(v) for k, v in value.items() if v not in (None, "")}
        return parsed or None
    return None


def _parse_project_descriptions(value: object) -> Dict[str, str]:
    """Parse per-config project description overrides."""
    if isinstance(value, dict):
        return {str(title): str(description) for title, description in value.items()}
    return {}
