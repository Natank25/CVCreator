from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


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
        }
        if self.date_range:
            result["date_range"] = self.date_range
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, object]) -> "CVConfig":
        """Create a CVConfig instance from a dictionary."""
        return cls(
            name=str(data["name"]),
            template=str(data.get("template", "minimal")),
            filter_tags=[str(t) for t in data.get("filter_tags", [])],
            selected_projects=[str(p) for p in data.get("selected_projects", [])],
            selected_skill_groups=[str(group) for group in data.get("selected_skill_groups", [])],
            selected_skills=[str(skill) for skill in data.get("selected_skills", [])],
            selected_technologies=[str(technology) for technology in data.get("selected_technologies", [])],
            date_range=_parse_date_range(data.get("date_range")),
            project_descriptions=_parse_project_descriptions(
                data.get("project_descriptions")
            ),
        )


def _parse_date_range(value: object) -> Optional[Dict[str, str]]:
    """Parse date range from dictionary data."""
    if isinstance(value, dict) and value:
        return {str(k): str(v) for k, v in value.items()}
    return None


def _parse_project_descriptions(value: object) -> Dict[str, str]:
    """Parse per-config project description overrides."""
    if isinstance(value, dict):
        return {str(title): str(description) for title, description in value.items()}
    return {}
