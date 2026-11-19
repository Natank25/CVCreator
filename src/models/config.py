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
    date_range: Optional[Dict[str, str]] = None

    def to_dict(self) -> Dict[str, object]:
        """Convert to dictionary for serialization."""
        result: Dict[str, object] = {
            "name": self.name,
            "template": self.template,
            "filter_tags": self.filter_tags,
            "selected_projects": self.selected_projects,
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
            date_range=_parse_date_range(data.get("date_range")),
        )


def _parse_date_range(value: object) -> Optional[Dict[str, str]]:
    """Parse date range from dictionary data."""
    if isinstance(value, dict) and value:
        return {str(k): str(v) for k, v in value.items()}
    return None
