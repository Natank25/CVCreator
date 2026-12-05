from __future__ import annotations

from typing import List, Tuple

from src.models.config import CVConfig
from src.models.personal import PersonalInfo
from src.models.project import Project
from src.services.filter_service import FilterService


class CVBuilder:
    """Turns a saved configuration into the data passed to a template.

    This is the single place that decides which projects and content a config
    selects, so the GUI and the CLI always produce the same CV.
    """

    def __init__(self, filter_service: FilterService | None = None) -> None:
        self._filter = filter_service or FilterService()

    def select_projects(self, projects: List[Project], config: CVConfig) -> List[Project]:
        """Return the projects a config selects, in library order.

        Tag filters take precedence over explicit titles; with neither, every
        project is selected. The config's date range is then applied.

        Raises:
            ValueError: If the config's date range contains an invalid date.
        """
        if config.filter_tags:
            selected = self._filter.filter_by_tags(projects, config.filter_tags)
        elif config.selected_projects:
            selected = self._filter.select_by_titles(projects, config.selected_projects)
        else:
            selected = list(projects)
        return self._filter.filter_by_date_range(selected, config.date_range)

    def missing_projects(self, projects: List[Project], config: CVConfig) -> List[str]:
        """Return titles the config names that no longer exist in the library."""
        existing = {project.title.strip().casefold() for project in projects}
        return [
            title for title in config.selected_projects
            if title.strip().casefold() not in existing
        ]

    def apply_content(
        self, personal: PersonalInfo, projects: List[Project], config: CVConfig
    ) -> Tuple[PersonalInfo, List[Project]]:
        """Apply skill, technology and description selections without mutating inputs."""
        return self._filter.apply_content_filters(personal, projects, config)

    def build(
        self, personal: PersonalInfo, projects: List[Project], config: CVConfig
    ) -> Tuple[PersonalInfo, List[Project]]:
        """Select projects and apply content filters in one step."""
        selected = self.select_projects(projects, config)
        return self.apply_content(personal, selected, config)
