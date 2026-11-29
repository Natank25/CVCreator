from __future__ import annotations

from dataclasses import replace
from typing import Dict, List

from src.models.config import CVConfig
from src.models.personal import PersonalInfo
from src.models.project import Project


class FilterService:
    """Handles filtering of projects and CV content.

    Single responsibility: filtering logic only.
    """

    def filter_by_tags(
        self, projects: List[Project], tags: List[str]
    ) -> List[Project]:
        """Filter projects that match all given tags.

        A project matches if it has at least one of the given tags.

        Args:
            projects: List of projects to filter.
            tags: Tags to filter by.

        Returns:
            Filtered list of projects.
        """
        if not tags:
            return projects

        normalized_tags = {tag.strip().lower() for tag in tags}
        result: List[Project] = []
        for project in projects:
            project_tags = {tag.lower() for tag in project.tags}
            if project_tags & normalized_tags:
                result.append(project)
        return result

    def filter_by_date_range(
        self, projects: List[Project], date_range: Dict[str, str]
    ) -> List[Project]:
        """Filter projects by date range.

        Args:
            projects: List of projects to filter.
            date_range: Dictionary with optional 'start' and/or 'end' keys
                        in YYYY-MM-DD format.

        Returns:
            Filtered list of projects.
        """
        if not date_range:
            return projects

        result: List[Project] = []
        for project in projects:
            if not project.start_date:
                continue

            matches = True
            if "start" in date_range and project.start_date:
                if project.start_date < date_range["start"]:
                    matches = False
            if "end" in date_range and project.end_date:
                if project.end_date > date_range["end"]:
                    matches = False
            if "end" in date_range and project.end_date is None:
                # Projects without end date are considered ongoing
                pass

            if matches:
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
        title_set = {title.lower() for title in titles}
        return [p for p in projects if p.title.lower() in title_set]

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

        return personal, projects
