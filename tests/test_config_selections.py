import os
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QComboBox, QListWidget, QTreeWidget

from src.models.config import CVConfig
from src.models.personal import PersonalInfo
from src.models.project import Project
from src.services.filter_service import FilterService
from src.ui.screens.configs import ConfigEditDialog
from src.utils.file_io import write_yaml


class ConfigSelectionsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_config_selection_fields_round_trip_and_old_configs_default_empty(self) -> None:
        config = CVConfig(
            name="Engineering",
            selected_skill_groups=["Tools"],
            selected_skills=["Docker"],
            selected_technologies=["Python"],
            project_descriptions={"App": "Config-specific description"},
        )

        self.assertEqual(CVConfig.from_dict(config.to_dict()), config)
        legacy = CVConfig.from_dict({"name": "Legacy"})
        self.assertEqual(legacy.selected_skill_groups, [])
        self.assertEqual(legacy.selected_skills, [])
        self.assertEqual(legacy.selected_technologies, [])
        self.assertEqual(legacy.project_descriptions, {})

    def test_config_dialog_offers_unique_skills_and_persists_checked_options(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            personal_path = os.path.join(directory, "personal.yaml")
            projects_path = os.path.join(directory, "projects.yaml")
            templates_path = os.path.join(directory, "templates")
            os.makedirs(templates_path)
            for template in ("minimal", "detailed"):
                template_path = os.path.join(templates_path, f"{template}.html")
                with open(template_path, "w") as template_file:
                    template_file.write("<html></html>")
            write_yaml(
                personal_path,
                {
                    "name": "Test Person",
                    "skills": {"Languages": ["Python", "C++"], "Tools": ["Python", "Docker"]},
                },
            )
            write_yaml(
                projects_path,
                {
                    "projects": [
                        {"title": "App", "description": "App", "technologies": ["Python", "Qt"], "tags": ["Backend"]},
                        {"title": "Service", "description": "Service", "technologies": ["Qt", "Rust"], "tags": ["Design"]},
                    ]
                },
            )
            with (
                patch("src.ui.screens.configs.PERSONAL_FILE", personal_path),
                patch("src.ui.screens.configs.PROJECTS_FILE", projects_path),
                patch("src.ui.screens.configs.TEMPLATES_DIR_PATH", templates_path),
            ):
                dialog = ConfigEditDialog(CVConfig(name=""))
                self.addCleanup(dialog.close)
                self.assertIsInstance(dialog._template_input, QComboBox)
                self.assertEqual(
                    [
                        dialog._template_input.itemData(index)
                        for index in range(dialog._template_input.count())
                    ],
                    ["detailed", "minimal"],
                )
                self.assertEqual(
                    [
                        dialog._projects_input.item(index).text()
                        for index in range(dialog._projects_input.count())
                    ],
                    ["App", "Service"],
                )
                self.assertEqual(
                    [dialog._tags_input.item(index).text() for index in range(dialog._tags_input.count())],
                    ["backend", "design"],
                )
                self.assertEqual(
                    [
                        dialog._description_project_combo.itemData(index)
                        for index in range(dialog._description_project_combo.count())
                    ],
                    ["App", "Service"],
                )
                self.assertIsInstance(dialog._skills_tree, QTreeWidget)
                self.assertEqual(dialog._skills_tree.topLevelItemCount(), 2)

                dialog._skill_tree_group_items["Tools"].setCheckState(
                    0, Qt.CheckState.Checked
                )
                dialog._skill_tree_skill_items["Docker"][0].setCheckState(
                    0, Qt.CheckState.Checked
                )
                python_items = dialog._skill_tree_skill_items["Python"]
                self.assertEqual(len(python_items), 2)
                python_items[0].setCheckState(0, Qt.CheckState.Checked)
                self.assertTrue(
                    all(item.checkState(0) == Qt.CheckState.Checked for item in python_items)
                )
                self._check(dialog._projects_input, "App")
                self._check(dialog._tags_input, "backend")
                dialog._description_project_combo.setCurrentIndex(
                    dialog._description_project_combo.findData("App")
                )
                dialog._description_input.setPlainText("Customized App description")
                dialog._description_project_combo.setCurrentIndex(
                    dialog._description_project_combo.findData("Service")
                )
                dialog._description_input.setPlainText("Customized Service description")
                dialog._description_project_combo.setCurrentIndex(
                    dialog._description_project_combo.findData("App")
                )
                dialog._template_input.setCurrentIndex(
                    dialog._template_input.findData("detailed")
                )
                self.assertIsInstance(dialog._technologies_tree, QTreeWidget)
                self.assertEqual(dialog._technologies_tree.topLevelItemCount(), 2)
                app_item = dialog._technology_tree_project_items["App"]
                self.assertFalse(app_item.flags() & Qt.ItemFlag.ItemIsUserCheckable)
                self.assertEqual(app_item.childCount(), 2)
                app_item.setExpanded(False)
                self.assertFalse(app_item.isExpanded())
                self.assertEqual(dialog._technologies_tree.topLevelItem(0).text(0), "App")

                qt_items = dialog._technology_tree_technology_items["Qt"]
                self.assertEqual(len(qt_items), 2)
                qt_items[0].setCheckState(0, Qt.CheckState.Checked)
                self.assertTrue(
                    all(item.checkState(0) == Qt.CheckState.Checked for item in qt_items)
                )
                dialog._name_input.setText("Engineering")
                dialog._on_accept()

                result = dialog.get_config()
                self.assertIsNotNone(result)
                self.assertEqual(result.template, "detailed")
                self.assertEqual(result.filter_tags, ["backend"])
                self.assertEqual(result.selected_projects, ["App"])
                self.assertEqual(
                    result.project_descriptions,
                    {
                        "App": "Customized App description",
                        "Service": "Customized Service description",
                    },
                )
                self.assertEqual(result.selected_skill_groups, ["Tools"])
                self.assertEqual(result.selected_skills, ["Docker", "Python"])
                self.assertEqual(result.selected_technologies, ["Qt"])

    def test_content_filters_apply_group_skill_and_technology_selection_without_mutation(self) -> None:
        personal = PersonalInfo(
            name="Test Person",
            skills={"Languages": ["Python", "C++"], "Tools": ["Docker", "CMake"]},
        )
        projects = [
            Project(title="App", description="App", technologies=["Python", "Qt"]),
            Project(title="Service", description="Service", technologies=["C++", "Docker"]),
        ]
        config = CVConfig(
            name="Engineering",
            selected_skill_groups=["Tools"],
            selected_skills=["docker", "Python"],
            selected_technologies=["python", "Docker"],
            project_descriptions={"App": "A tailored description"},
        )

        filtered_personal, filtered_projects = FilterService().apply_content_filters(
            personal, projects, config
        )

        self.assertEqual(filtered_personal.skills, {"Tools": ["Docker"]})
        self.assertEqual([project.technologies for project in filtered_projects], [["Python"], ["Docker"]])
        self.assertEqual(filtered_projects[0].description, "A tailored description")
        self.assertEqual(personal.skills["Languages"], ["Python", "C++"])
        self.assertEqual(projects[0].technologies, ["Python", "Qt"])
        self.assertEqual(projects[0].description, "App")

    def test_summary_override_round_trips_and_is_omitted_when_empty(self) -> None:
        config = CVConfig(name="Graphics", summary="Graphics-focused summary")

        self.assertEqual(config.to_dict()["summary"], "Graphics-focused summary")
        self.assertEqual(CVConfig.from_dict(config.to_dict()), config)
        self.assertNotIn("summary", CVConfig(name="Plain").to_dict())
        self.assertEqual(CVConfig.from_dict({"name": "Legacy"}).summary, "")

    def test_content_filters_replace_summary_only_when_override_is_set(self) -> None:
        personal = PersonalInfo(name="Test Person", summary="General summary")

        overridden, _ = FilterService().apply_content_filters(
            personal, [], CVConfig(name="Graphics", summary="  Graphics summary \n")
        )
        kept, _ = FilterService().apply_content_filters(
            personal, [], CVConfig(name="Plain", summary="   ")
        )

        self.assertEqual(overridden.summary, "Graphics summary")
        self.assertEqual(kept.summary, "General summary")
        self.assertEqual(personal.summary, "General summary")

    def test_config_dialog_saves_summary_override(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            personal_path = os.path.join(directory, "personal.yaml")
            templates_path = os.path.join(directory, "templates")
            os.makedirs(templates_path)
            with open(os.path.join(templates_path, "minimal.html"), "w") as template_file:
                template_file.write("<html></html>")
            write_yaml(personal_path, {"name": "Test Person", "summary": "General summary"})
            with (
                patch("src.ui.screens.configs.PERSONAL_FILE", personal_path),
                patch("src.ui.screens.configs.PROJECTS_FILE", os.path.join(directory, "none.yaml")),
                patch("src.ui.screens.configs.TEMPLATES_DIR_PATH", templates_path),
            ):
                dialog = ConfigEditDialog(CVConfig(name="Graphics", summary="Old override"))
                self.addCleanup(dialog.close)
                self.assertEqual(dialog._summary_input.toPlainText(), "Old override")
                self.assertEqual(dialog._summary_input.placeholderText(), "General summary")

                dialog._summary_input.setPlainText("  Graphics summary  ")
                dialog._on_accept()
                self.assertEqual(dialog.get_config().summary, "Graphics summary")

                dialog._summary_input.setPlainText("General summary")
                dialog._on_accept()
                self.assertEqual(dialog.get_config().summary, "")

    @staticmethod
    def _check(widget: QListWidget, text: str) -> None:
        for index in range(widget.count()):
            item = widget.item(index)
            if item.text() == text:
                item.setCheckState(Qt.CheckState.Checked)
                return
        raise AssertionError(f"Checklist item not found: {text}")


if __name__ == "__main__":
    unittest.main()