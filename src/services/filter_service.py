from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from typing import Dict, List, Optional

from src.models.config import CVConfig
from src.models.personal import PersonalInfo
from src.models.project import Project
from src.utils.dates import parse_date


class FilterService:
    """Handles filtering of projects and CV content.

    Single responsibility: filtering logic only.
    """

    def filter_by_tags(
        self, projects: List[Project], tags: List[str]
    ) -> List[Project]:
        """Keep projects that have at least one of the given tags (case-insensitive).

        Args:
            projects: List of projects to filter.
            tags: Tags to filter by. An empty list keeps every project.

        Returns:
            Filtered list of projects.
        """
        normalized_tags = {tag.strip().casefold() for tag in tags if tag.strip()}
        if not normalized_tags:
            return projects

        return [
            project for project in projects
            if {tag.strip().casefold() for tag in project.tags} & normalized_tags
        ]

    def filter_by_date_range(
        self, projects: List[Project], date_range: Optional[Dict[str, str]]
    ) -> List[Project]:
        """Keep projects that fall inside a date range.

        A project matches when it starts on or after ``start`` and ends on or
        before ``end``. Ongoing projects (no end date) satisfy any ``end``
        bound. Projects without a parsable start date are excluded whenever a
        range is given.

        Args:
            projects: List of projects to filter.
            date_range: Mapping with optional 'start' and/or 'end' keys in
                DD-MM-YYYY or MM-YYYY format. Empty or None keeps every project.

        Returns:
            Filtered list of projects.

        Raises:
            ValueError: If a bound of the range is not a valid date.
        """
        if not date_range:
            return projects

        range_start = _parse_bound(date_range.get("start"), "start")
        range_end = _parse_bound(date_range.get("end"), "end")
        if range_start is None and range_end is None:
            return projects

        result: List[Project] = []
        for project in projects:
            project_start = parse_date(project.start_date)
            if project_start is None:
                continue
            if range_start is not None and project_start < range_start:
                continue
            project_end = parse_date(project.end_date) if project.end_date else None
            if range_end is not None and project_end is not None and project_end > range_end:
                continue
            result.append(project)
        return result

    def select_by_titles(
        self, projects: List[Project], titles: List[str]
    ) -> List[Project]:
        """Select projects by their titles.

        Args:
            projects: List of all projects.
            titles: Titles to select.

        Returns:
            List of projects whose titles match.
        """
        title_set = {title.strip().casefold() for title in titles}
        return [p for p in projects if p.title.strip().casefold() in title_set]

    def filter_by_type(
        self, projects: List[Project], project_type: str
    ) -> List[Project]:
        """Filter projects by type (e.g. 'personal', 'academic').

        Args:
            projects: List of projects to filter.
            project_type: Type to filter by.

        Returns:
            Filtered list of projects.
        """
        if not project_type:
            return projects
        normalized = project_type.strip().lower()
        return [p for p in projects if p.project_type.lower() == normalized]

    def apply_content_filters(
        self,
        personal: PersonalInfo,
        projects: List[Project],
        config: CVConfig,
    ) -> tuple[PersonalInfo, List[Project]]:
        """Apply config selections and project overrides without mutating source data."""
        selected_groups = set(config.selected_skill_groups)
        selected_skills = {skill.casefold() for skill in config.selected_skills}
        if selected_groups or selected_skills:
            filtered_skills = {}
            for group, skills in personal.skills.items():
                if selected_groups and group not in selected_groups:
                    continue
                matching_skills = [
                    skill for skill in skills
                    if not selected_skills or skill.casefold() in selected_skills
                ]
                if matching_skills:
                    filtered_skills[group] = matching_skills
            personal = replace(personal, skills=filtered_skills)

        if config.summary.strip():
            personal = replace(personal, summary=config.summary.strip())

        if config.selected_technologies:
            selected_technologies = {
                technology.casefold() for technology in config.selected_technologies
            }
            projects = [
                replace(
                    project,
                    technologies=[
                        technology for technology in project.technologies
                        if technology.casefold() in selected_technologies
                    ],
                )
                for project in projects
            ]

        if config.project_descriptions:
            projects = [
                replace(project, description=config.project_descriptions[project.title])
                if project.title in config.project_descriptions
                else project
                for project in projects
            ]

        detailed = {title.strip().casefold() for title in config.detailed_projects}
        projects = [
            project if project.title.strip().casefold() in detailed
            else replace(project, highlights=[])
            for project in projects
        ]

        return personal, projects


def _parse_bound(value: Optional[str], name: str) -> Optional[datetime]:
    """Parse one bound of a date range, rejecting invalid non-empty values."""
    if not value:
        return None
    parsed = parse_date(value)
    if parsed is None:
        raise ValueError(
            f"Invalid date range {name} '{value}': use DD-MM-YYYY or MM-YYYY"
        )
    return parsed
