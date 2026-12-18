from __future__ import annotations

from pathlib import Path
from typing import List

from jinja2 import Environment, FileSystemLoader

from src.models.personal import PersonalInfo
from src.models.project import Project
from src.utils.dates import calculate_duration, format_date_display, format_weeks


class TemplateService:
    """Handles loading and rendering Jinja2 CV templates.

    Single responsibility: template rendering only.
    """

    def __init__(self, templates_dir: str) -> None:
        """Initialize the template service.

        Args:
            templates_dir: Path to the directory containing Jinja2 templates.
        """
        self._templates_dir = templates_dir
        self._env = Environment(
            loader=FileSystemLoader(templates_dir),
            autoescape=True,
        )
        self._env.filters["format_date"] = format_date_display
        self._env.filters["duration"] = calculate_duration
        self._env.filters["weeks"] = format_weeks

    def render(
        self, template_name: str, personal: PersonalInfo, projects: List[Project]
    ) -> str:
        """Render a CV template with personal info and projects.

        Args:
            template_name: Name of the template file (without .html extension).
            personal: PersonalInfo data for the CV.
            projects: List of projects to include in the CV.

        Returns:
            Rendered HTML string.

        Raises:
            TemplateNotFound: If the template does not exist.
        """
        template = self._env.get_template(f"{template_name}.html")
        return template.render(
            personal=personal,
            projects=projects,
        )

    def list_templates(self) -> List[str]:
        """List available templates.

        Returns:
            List of template names (without .html extension).
        """
        path = Path(self._templates_dir)
        if not path.is_dir():
            return []
        templates = [
            filename.stem for filename in path.iterdir()
            if filename.is_file() and filename.suffix == ".html"
        ]
        return sorted(templates)
