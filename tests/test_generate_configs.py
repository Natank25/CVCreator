import os
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication

from src.models.config import CVConfig
from src.models.personal import PersonalInfo
from src.models.project import Project
from src.ui.screens.generate import GenerateScreen
from src.utils.file_io import write_yaml


class StubProjectService:
    def __init__(self, projects: list[Project]):
        self._projects = projects

    def list_projects(self) -> list[Project]:
        return self._projects


class GenerateConfigTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self) -> None:
        self.projects = [
            Project(title="Alpha", description="Backend app", tags=["backend"]),
            Project(title="Beta", description="Design tool", tags=["design"]),
        ]

    def _create_screen(self, config: CVConfig, config_dir: str) -> GenerateScreen:
        write_yaml(os.path.join(config_dir, "saved.yaml"), config.to_dict())
        config_dir_patch = patch(
            "src.ui.screens.generate.CONFIGS_DIR_PATH", config_dir
        )
        config_dir_patch.start()
        self.addCleanup(config_dir_patch.stop)
        screen = GenerateScreen(StubProjectService(self.projects))
        self.addCleanup(screen.close)
        return screen

    def test_saved_config_selects_template_and_projects_by_title(self) -> None:
        with tempfile.TemporaryDirectory() as config_dir:
            screen = self._create_screen(
                CVConfig(name="Design CV", template="detailed", selected_projects=["Beta"]),
                config_dir,
            )

            self.assertEqual(screen._saved_config_combo.itemText(1), "Design CV")
            screen._saved_config_combo.setCurrentIndex(1)

            self.assertEqual(screen._template_combo.currentData(), "detailed")
            self.assertEqual([p.title for p in screen._get_selected_projects()], ["Beta"])

    def test_saved_config_filters_by_tags_before_selected_project_titles(self) -> None:
        with tempfile.TemporaryDirectory() as config_dir:
            screen = self._create_screen(
                CVConfig(
                    name="Backend CV",
                    filter_tags=["backend"],
                    selected_projects=["Beta"],
                ),
                config_dir,
            )

            screen._saved_config_combo.setCurrentIndex(1)

            self.assertEqual(screen._active_tags, ["backend"])
            self.assertEqual([p.title for p in screen._get_selected_projects()], ["Alpha"])

    def test_saved_config_filters_skills_and_technologies_in_preview(self) -> None:
        with tempfile.TemporaryDirectory() as config_dir:
            self.projects = [
                Project(
                    title="Alpha",
                    description="Backend app",
                    tags=["backend"],
                    technologies=["Python", "Docker"],
                )
            ]
            screen = self._create_screen(
                CVConfig(
                    name="Tools CV",
                    selected_projects=["Alpha"],
                    selected_skill_groups=["Tools"],
                    selected_skills=["Docker"],
                    selected_technologies=["Docker"],
                    project_descriptions={"Alpha": "Tailored for this CV"},
                ),
                config_dir,
            )
            screen._saved_config_combo.setCurrentIndex(1)
            screen._load_personal = lambda: PersonalInfo(
                name="Test Person",
                skills={"Languages": ["Python"], "Tools": ["Docker", "CMake"]},
            )

            with patch.object(screen._template_service, "render", return_value="preview") as render:
                with patch.object(screen, "_display_preview") as display_preview:
                    screen._update_preview()

            display_preview.assert_called_once_with("preview")
            rendered_personal, rendered_projects = render.call_args.args[1:]
            self.assertEqual(rendered_personal.skills, {"Tools": ["Docker"]})
            self.assertEqual([project.technologies for project in rendered_projects], [["Docker"]])
            self.assertEqual(
                [project.description for project in rendered_projects],
                ["Tailored for this CV"],
            )


if __name__ == "__main__":
    unittest.main()