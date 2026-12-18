import tempfile
import unittest
from pathlib import Path

from src.models.personal import PersonalInfo
from src.models.project import Project
from src.services.project_service import ProjectService
from src.services.template_service import TemplateService
from src.utils.file_io import write_yaml


class ProjectMemberCountTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.projects_file = str(Path(self.temp_dir.name) / "projects.yaml")
        write_yaml(self.projects_file, {"projects": []})
        self.service = ProjectService(self.projects_file)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_member_count_is_saved_loaded_and_edited(self) -> None:
        project = Project(
            title="Team Project",
            description="A collaborative project.",
            member_count=4,
        )

        self.service.add_project(project)
        self.assertEqual(self.service.get_project("Team Project").member_count, 4)

        updated = self.service.edit_project("Team Project", member_count=6)
        self.assertEqual(updated.member_count, 6)
        self.assertEqual(self.service.get_project("Team Project").member_count, 6)

    def test_missing_member_count_remains_compatible(self) -> None:
        ProjectService(self.projects_file)._save_projects(
            [Project(title="Old Project", description="An existing project.")]
        )

        self.assertIsNone(self.service.get_project("Old Project").member_count)

    def test_non_positive_member_count_is_rejected(self) -> None:
        project = Project(
            title="Invalid Team",
            description="A project with an invalid team size.",
            member_count=0,
        )

        with self.assertRaises(ValueError):
            self.service.add_project(project)

    def test_built_in_templates_render_member_count(self) -> None:
        project = Project(
            title="Team Project",
            description="A collaborative project.",
            member_count=4,
        )
        one_member_project = Project(
            title="Solo Project",
            description="A solo project.",
            member_count=1,
        )
        project_without_count = Project(
            title="Unknown Team",
            description="A project with an unknown team size.",
        )
        personal = PersonalInfo(name="Test Person")
        templates = Path(__file__).resolve().parents[1] / "templates"
        template_service = TemplateService(str(templates))

        for template_name in ("minimal", "detailed", "ats"):
            with self.subTest(template=template_name):
                rendered = template_service.render(template_name, personal, [project])
                self.assertIn("4 membres", rendered)
                one_member_rendered = template_service.render(
                    template_name, personal, [one_member_project]
                )
                self.assertIn("1 membre", one_member_rendered)
                self.assertNotIn("1 membres", one_member_rendered)
                unknown_count_rendered = template_service.render(
                    template_name, personal, [project_without_count]
                )
                self.assertNotIn("membre", unknown_count_rendered)


if __name__ == "__main__":
    unittest.main()