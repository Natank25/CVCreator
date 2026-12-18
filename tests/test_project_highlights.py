import os
import tempfile
import unittest
from pathlib import Path

from src.models.config import CVConfig
from src.models.personal import PersonalInfo
from src.models.project import Project
from src.services.cv_builder import CVBuilder
from src.services.project_service import ProjectService
from src.services.template_service import TemplateService
from src.utils.file_io import write_yaml


class ProjectHighlightsTests(unittest.TestCase):
    def test_highlights_round_trip_and_are_omitted_when_empty(self) -> None:
        project = Project(title="App", description="Short", highlights=["Built X", "Shipped Y"])

        self.assertEqual(Project.from_dict(project.to_dict()), project)
        self.assertNotIn("highlights", Project(title="App", description="Short").to_dict())
        self.assertEqual(Project.from_dict({"title": "App", "description": "Short"}).highlights, [])

    def test_service_strips_highlights_and_drops_blank_lines(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, "projects.yaml")
            write_yaml(path, {"projects": []})
            service = ProjectService(path)
            service.add_project(
                Project(title="App", description="Short", highlights=["  Built X ", "", "   "])
            )
            self.assertEqual(service.get_project("App").highlights, ["Built X"])

            service.edit_project("App", highlights=["Shipped Y", " "])
            self.assertEqual(service.get_project("App").highlights, ["Shipped Y"])

    def test_config_detailed_projects_defaults_to_empty_and_round_trips(self) -> None:
        self.assertEqual(CVConfig.from_dict({"name": "Legacy"}).detailed_projects, [])
        config = CVConfig(name="ATS", detailed_projects=["App"])
        self.assertEqual(CVConfig.from_dict(config.to_dict()), config)

    def test_detailed_projects_keep_highlights_and_others_lose_them(self) -> None:
        projects = [
            Project(title="App", description="App", highlights=["App point"]),
            Project(title="Service", description="Service", highlights=["Service point"]),
        ]
        personal = PersonalInfo(name="Test Person")
        builder = CVBuilder()

        _, none_detailed = builder.build(personal, projects, CVConfig(name="None"))
        self.assertEqual([p.highlights for p in none_detailed], [[], []])

        _, detailed = builder.build(
            personal, projects, CVConfig(name="Some", detailed_projects=["app"])
        )
        self.assertEqual([p.highlights for p in detailed], [["App point"], []])
        self.assertEqual(projects[1].highlights, ["Service point"])

    def test_built_in_templates_render_highlights(self) -> None:
        templates = Path(__file__).resolve().parents[1] / "templates"
        template_service = TemplateService(str(templates))
        project = Project(title="App", description="Short", highlights=["Built the renderer"])

        for template_name in ("minimal", "detailed", "editorial", "ats"):
            with self.subTest(template=template_name):
                rendered = template_service.render(
                    template_name, PersonalInfo(name="Test Person"), [project]
                )
                self.assertIn("<li>Built the renderer</li>", rendered)


if __name__ == "__main__":
    unittest.main()
