from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.models.project import Project
from src.utils.file_io import read_yaml, write_yaml
from src.utils.validators import (
    validate_duration_weeks,
    validate_member_count,
    validate_optional_date,
    validate_project_description,
    validate_project_title,
    validate_tags,
    validate_technologies,
)


class ProjectService:
    """Handles CRUD operations for projects in the project library.

    Single responsibility: project data management only.
    """

    def __init__(self, projects_file: str) -> None:
        """Initialize the service with the path to the projects YAML file.

        Args:
            projects_file: Path to the projects.yaml file.
        """
        self._projects_file = projects_file

    def _load_projects(self) -> List[Project]:
        """Load all projects from the YAML file.

        Returns:
            List of Project instances.
        """
        data = read_yaml(self._projects_file)
        raw_projects: List[Dict[str, Any]] = data.get("projects", [])
        return [Project.from_dict(p) for p in raw_projects]

    def _save_projects(self, projects: List[Project]) -> None:
        """Save all projects to the YAML file.

        Args:
            projects: List of Project instances to save.
        """
        data: Dict[str, Any] = {
            "projects": [p.to_dict() for p in projects]
        }
        write_yaml(self._projects_file, data)

    def list_projects(self) -> List[Project]:
        """List all projects in the library.

        Returns:
            List of all Project instances.
        """
        return self._load_projects()

    def get_project(self, title: str) -> Optional[Project]:
        """Get a project by title.

        Args:
            title: Project title to search for.

        Returns:
            Project instance if found, None otherwise.
        """
        projects = self._load_projects()
        for project in projects:
            if project.title.lower() == title.lower():
                return project
        return None

    def add_project(self, project: Project) -> None:
        """Add a new project to the library.

        Args:
            project: Project instance to add.

        Raises:
            ValueError: If validation fails or project already exists.
        """
        title_error = validate_project_title(project.title)
        if title_error:
            raise ValueError(title_error)

        desc_error = validate_project_description(project.description)
        if desc_error:
            raise ValueError(desc_error)

        member_count_error = validate_member_count(project.member_count)
        if member_count_error:
            raise ValueError(member_count_error)

        duration_error = validate_duration_weeks(project.duration_weeks)
        if duration_error:
            raise ValueError(duration_error)

        for field_name, value in (
            ("Start date", project.start_date),
            ("End date", project.end_date),
        ):
            date_error = validate_optional_date(value, field_name)
            if date_error:
                raise ValueError(date_error)

        existing = self.get_project(project.title)
        if existing is not None:
            raise ValueError(f"Project '{project.title}' already exists")

        project.tags = validate_tags(project.tags)
        project.technologies = validate_technologies(project.technologies)
        project.highlights = _clean_highlights(project.highlights)

        projects = self._load_projects()
        projects.append(project)
        self._save_projects(projects)

    def edit_project(self, title: str, **kwargs: Any) -> Project:
        """Edit an existing project.

        Args:
            title: Title of the project to edit.
            **kwargs: Fields to update (description, technologies, tags, etc.).

        Returns:
            Updated Project instance.

        Raises:
            ValueError: If project not found or validation fails.
        """
        projects = self._load_projects()
        target: Optional[Project] = None
        for project in projects:
            if project.title.lower() == title.lower():
                target = project
                break

        if target is None:
            raise ValueError(f"Project '{title}' not found")

        if "description" in kwargs:
            desc_error = validate_project_description(kwargs["description"])
            if desc_error:
                raise ValueError(desc_error)
            target.description = kwargs["description"]

        if "highlights" in kwargs:
            target.highlights = _clean_highlights(kwargs["highlights"])

        if "technologies" in kwargs:
            target.technologies = validate_technologies(kwargs["technologies"])

        if "tags" in kwargs:
            target.tags = validate_tags(kwargs["tags"])

        if "start_date" in kwargs:
            date_error = validate_optional_date(kwargs["start_date"], "Start date")
            if date_error:
                raise ValueError(date_error)
            target.start_date = kwargs["start_date"] or ""

        if "end_date" in kwargs:
            date_error = validate_optional_date(kwargs["end_date"], "End date")
            if date_error:
                raise ValueError(date_error)
            target.end_date = kwargs["end_date"] or None

        if "links" in kwargs:
            target.links = kwargs["links"]

        if "project_type" in kwargs:
            target.project_type = kwargs["project_type"]

        if "member_count" in kwargs:
            member_count_error = validate_member_count(kwargs["member_count"])
            if member_count_error:
                raise ValueError(member_count_error)
            target.member_count = kwargs["member_count"]

        if "duration_weeks" in kwargs:
            duration_error = validate_duration_weeks(kwargs["duration_weeks"])
            if duration_error:
                raise ValueError(duration_error)
            target.duration_weeks = kwargs["duration_weeks"]

        self._save_projects(projects)
        return target

    def delete_project(self, title: str) -> bool:
        """Delete a project from the library.

        Args:
            title: Title of the project to delete.

        Returns:
            True if deleted, False if not found.
        """
        projects = self._load_projects()
        new_projects = [p for p in projects if p.title.lower() != title.lower()]

        if len(new_projects) == len(projects):
            return False

        self._save_projects(new_projects)
        return True


def _clean_highlights(highlights: List[str]) -> List[str]:
    """Strip each highlight and drop empty ones."""
    return [line.strip() for line in highlights if line and line.strip()]
