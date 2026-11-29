import os
import tempfile
import unittest
from dataclasses import replace
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QDialog, QLineEdit, QMessageBox

from src.models.config import CVConfig
from src.models.personal import Education
from src.models.project import Project
from src.services.project_service import ProjectService
from src.ui.screens.projects import ProjectsScreen
from src.ui.theme import DARK_THEME
from src.ui.widgets.entity_table import (
    ColumnDef,
    DialogConfig,
    EntityDescriptor,
    EntityTableScreen,
    YamlDirStorage,
    YamlListStorage,
)
from src.utils.file_io import write_yaml


class InlineEditDialog(QDialog):
    pass


class EntityTableInlineEditingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_editable_cell_saves_the_updated_entity(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            personal_path = os.path.join(directory, "personal.yaml")
            write_yaml(
                personal_path,
                {
                    "education": [
                        {
                            "institution": "Old School",
                            "degree": "Old Degree",
                            "start_date": "2020",
                        }
                    ]
                },
            )
            storage = YamlListStorage(
                personal_path,
                "education",
                from_dict=Education.from_dict,
            )
            screen_class = EntityTableScreen(
                EntityDescriptor(
                    title="Education",
                    columns=[
                        ColumnDef(
                            "Degree",
                            value=lambda item: item.degree,
                            edit_value=lambda item, value: replace(item, degree=value.strip()),
                        ),
                        ColumnDef("Institution", value=lambda item: item.institution),
                    ],
                    storage=storage,
                    dialog=DialogConfig(InlineEditDialog),
                )
            )
            screen = screen_class()

            degree_item = screen._table.item(0, 0)
            self.assertTrue(degree_item.flags() & Qt.ItemFlag.ItemIsEditable)
            self.assertFalse(
                screen._table.item(0, 1).flags() & Qt.ItemFlag.ItemIsEditable
            )

            degree_item.setText("New Degree")

            self.assertEqual(storage.load()[0].degree, "New Degree")
            self.assertFalse(
                any("Modifier" in button.text() for button in screen.findChildren(type(screen._add_btn)))
            )

    def test_long_values_do_not_resize_inline_edit_columns(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            self.addCleanup(self.app.setStyleSheet, self.app.styleSheet())
            self.app.setStyleSheet(DARK_THEME)
            long_description = "A long project description. " * 200
            service = ProjectService(os.path.join(directory, "projects.yaml"))
            service._save_projects(
                [Project(title="App", description=long_description, member_count=2)]
            )
            screen = ProjectsScreen(service)
            table = screen._table
            description_column = next(
                index
                for index in range(table.columnCount())
                if table.horizontalHeaderItem(index).text() == "Description"
            )
            description_item = table.item(0, description_column)

            self.assertEqual(table.columnWidth(description_column), 260)
            self.assertEqual(description_item.text(), long_description)
            self.assertEqual(table.textElideMode(), Qt.TextElideMode.ElideRight)

            screen.resize(1280, 640)
            screen.show()
            self.app.processEvents()
            table.setCurrentCell(0, description_column)
            QTest.keyClick(table, Qt.Key.Key_F2)
            self.app.processEvents()
            editor = table.findChild(QLineEdit)

            self.assertIsNotNone(editor)
            self.assertLessEqual(editor.width(), table.columnWidth(description_column))
            self.assertLessEqual(editor.sizeHint().height(), editor.height())

    def test_clearing_row_selection_clears_the_current_cell(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = ProjectService(os.path.join(directory, "projects.yaml"))
            service._save_projects(
                [Project(title="App", description="", member_count=2)]
            )
            screen = ProjectsScreen(service)
            table = screen._table
            table.selectRow(0)
            table.setCurrentCell(0, 0)

            self.assertTrue(table.selectionModel().hasSelection())
            self.assertTrue(table.currentIndex().isValid())

            table.clearSelection()

            self.assertFalse(table.selectionModel().hasSelection())
            self.assertFalse(table.currentIndex().isValid())

    def test_config_inline_edit_preserves_other_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            old_path = os.path.join(directory, "Old.yaml")
            other_path = os.path.join(directory, "Other.yaml")
            note_path = os.path.join(directory, "keep.txt")
            write_yaml(old_path, CVConfig(name="Old").to_dict())
            write_yaml(other_path, CVConfig(name="Other").to_dict())
            with open(note_path, "w", encoding="utf-8") as note:
                note.write("preserve")

            storage = YamlDirStorage(directory, from_dict=CVConfig.from_dict)
            items = storage.load()
            old_config = next(item for item in items if item.name == "Old")
            storage.edit(old_config, replace(old_config, name="Renamed"), items)

            self.assertFalse(os.path.exists(old_path))
            self.assertTrue(os.path.exists(os.path.join(directory, "Renamed.yaml")))
            self.assertTrue(os.path.exists(other_path))
            with open(note_path, encoding="utf-8") as note:
                self.assertEqual(note.read(), "preserve")

    def test_project_inline_edit_is_validated_and_persisted(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            projects_path = os.path.join(directory, "projects.yaml")
            service = ProjectService(projects_path)
            service._save_projects(
                [Project(title="App", description="An application.", member_count=2)]
            )
            screen = ProjectsScreen(service)
            member_column = next(
                index
                for index in range(screen._table.columnCount())
                if screen._table.horizontalHeaderItem(index).text() == "Membres"
            )

            screen._table.item(0, member_column).setText("6")
            self.assertEqual(service.get_project("App").member_count, 6)

            with patch.object(QMessageBox, "warning"):
                screen._table.item(0, member_column).setText("0")
            self.assertEqual(service.get_project("App").member_count, 6)
            self.assertEqual(screen._table.item(0, member_column).text(), "6")


if __name__ == "__main__":
    unittest.main()