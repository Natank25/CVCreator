from __future__ import annotations

from typing import List, Optional

from PyQt6.QtWidgets import (
    QHBoxLayout,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QMessageBox,
)
from PyQt6.QtCore import Qt

from src.models.project import Project
from src.services.project_service import ProjectService
from src.ui.widgets.project_form import ProjectFormDialog
from src.utils.dates import format_date_display, calculate_duration


class ProjectsScreen(QWidget):
    """Screen for managing projects with a table and add/edit/delete buttons."""

    def __init__(self, project_service: ProjectService, parent=None):
        super().__init__(parent)
        self._service = project_service
        self._projects: List[Project] = []
        self._setup_ui()
        self.refresh()

    def _setup_ui(self) -> None:
        """Set up the screen UI."""
        layout = QVBoxLayout(self)

        # Toolbar
        toolbar = QHBoxLayout()
        self._add_btn = QPushButton("➕ Ajouter")
        self._add_btn.clicked.connect(self._on_add)
        toolbar.addWidget(self._add_btn)

        self._edit_btn = QPushButton("✏️ Modifier")
        self._edit_btn.clicked.connect(self._on_edit)
        toolbar.addWidget(self._edit_btn)

        self._delete_btn = QPushButton("🗑️ Supprimer")
        self._delete_btn.clicked.connect(self._on_delete)
        toolbar.addWidget(self._delete_btn)

        self._refresh_btn = QPushButton("🔄 Actualiser")
        self._refresh_btn.clicked.connect(self.refresh)
        toolbar.addWidget(self._refresh_btn)

        layout.addLayout(toolbar)

        # Table
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self._table = QTableWidget()
        self._table.setColumnCount(5)
        self._table.setHorizontalHeaderLabels([
            "Titre", "Type", "Étiquettes", "Période", "Durée"
        ])
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        scroll.setWidget(self._table)
        layout.addWidget(scroll)

    def refresh(self) -> None:
        """Reload projects from the service and update the table."""
        try:
            self._projects = self._service.list_projects()
        except Exception as e:
            QMessageBox.warning(self, "Erreur", f"Impossible de charger les projets: {e}")
            return
        self._update_table()

    def _update_table(self) -> None:
        """Update the table with current projects."""
        self._table.setRowCount(len(self._projects))
        for i, project in enumerate(self._projects):
            self._table.setItem(i, 0, QTableWidgetItem(project.title))

            type_label = ""
            if project.project_type == "academic":
                type_label = "Académique"
            elif project.project_type == "personal":
                type_label = "Personnel"
            self._table.setItem(i, 1, QTableWidgetItem(type_label))

            tags = ", ".join(project.tags) if project.tags else ""
            self._table.setItem(i, 2, QTableWidgetItem(tags))

            start_display = format_date_display(project.start_date) if project.start_date else ""
            end_display = format_date_display(project.end_date) if project.end_date else "Présent"
            period = f"{start_display} – {end_display}" if start_display else "—"
            self._table.setItem(i, 3, QTableWidgetItem(period))

            duration = calculate_duration(project.start_date, project.end_date)
            self._table.setItem(i, 4, QTableWidgetItem(duration))

        self._table.resizeColumnsToContents()

    def _get_all_tags(self) -> List[str]:
        """Collect all tags from all projects for autocomplete."""
        all_tags: List[str] = []
        for p in self._projects:
            all_tags.extend(p.tags)
        return list(set(all_tags))

    def _on_add(self) -> None:
        """Open dialog to add a new project."""
        dialog = ProjectFormDialog(existing_tags=self._get_all_tags(), parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            project = dialog.get_project()
            if project:
                try:
                    self._service.add_project(project)
                    self.refresh()
                except ValueError as e:
                    QMessageBox.warning(self, "Erreur", str(e))

    def _on_edit(self) -> None:
        """Open dialog to edit the selected project."""
        selected = self._table.selectedItems()
        if not selected:
            QMessageBox.information(self, "Info", "Sélectionnez un projet à modifier.")
            return
        row = selected[0].row()
        project = self._projects[row]
        dialog = ProjectFormDialog(
            project=project,
            existing_tags=self._get_all_tags(),
            parent=self,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            new_project = dialog.get_project()
            if new_project:
                try:
                    self._service.edit_project(
                        project.title,
                        description=new_project.description,
                        technologies=new_project.technologies,
                        tags=new_project.tags,
                        start_date=new_project.start_date,
                        end_date=new_project.end_date,
                        links=new_project.links,
                        project_type=new_project.project_type,
                    )
                    self.refresh()
                except ValueError as e:
                    QMessageBox.warning(self, "Erreur", str(e))

    def _on_delete(self) -> None:
        """Delete the selected project after confirmation."""
        selected = self._table.selectedItems()
        if not selected:
            QMessageBox.information(self, "Info", "Sélectionnez un projet à supprimer.")
            return
        row = selected[0].row()
        project = self._projects[row]
        reply = QMessageBox.question(
            self,
            "Confirmer",
            f"Supprimer le projet '{project.title}' ?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self._service.delete_project(project.title)
                self.refresh()
            except Exception as e:
                QMessageBox.warning(self, "Erreur", f"Impossible de supprimer: {e}")

    def get_projects(self) -> List[Project]:
        """Return the current list of projects."""
        return list(self._projects)

    def get_all_tags(self) -> List[str]:
        """Return all tags from all projects."""
        return self._get_all_tags()
