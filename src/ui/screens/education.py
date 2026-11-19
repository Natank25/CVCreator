from __future__ import annotations

from typing import List

from PyQt6.QtWidgets import (
    QHBoxLayout,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QMessageBox,
    QDialog,
)

from src.models.personal import Education, PersonalInfo
from src.utils.file_io import read_yaml, write_yaml
from src.utils.dates import format_date_display
from src.ui.widgets.education_form import EducationFormDialog
from src.cli.options import PERSONAL_FILE


class EducationScreen(QWidget):
    """Screen for managing education entries."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._educations: List[Education] = []
        self._setup_ui()
        self.refresh()

    def _setup_ui(self) -> None:
        """Set up the screen UI."""
        layout = QVBoxLayout(self)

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

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self._table = QTableWidget()
        self._table.setColumnCount(4)
        self._table.setHorizontalHeaderLabels([
            "Diplôme", "Établissement", "Période", "Description"
        ])
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        scroll.setWidget(self._table)
        layout.addWidget(scroll)

    def refresh(self) -> None:
        """Reload education entries from personal.yaml."""
        try:
            data = read_yaml(PERSONAL_FILE)
            if data:
                personal = PersonalInfo.from_dict(data)
                self._educations = personal.education or []
            else:
                self._educations = []
        except Exception as e:
            QMessageBox.warning(self, "Erreur", f"Impossible de charger les formations: {e}")
            return
        self._update_table()

    def _update_table(self) -> None:
        """Update the table with current education entries."""
        self._table.setRowCount(len(self._educations))
        for i, edu in enumerate(self._educations):
            self._table.setItem(i, 0, QTableWidgetItem(edu.degree))
            self._table.setItem(i, 1, QTableWidgetItem(edu.institution))
            start_display = format_date_display(edu.start_date) if edu.start_date else ""
            end_display = format_date_display(edu.end_date) if edu.end_date else "Présent"
            period = f"{start_display} – {end_display}" if start_display else "—"
            self._table.setItem(i, 2, QTableWidgetItem(period))
            desc = edu.description[:50] + "..." if len(edu.description) > 50 else edu.description
            self._table.setItem(i, 3, QTableWidgetItem(desc))
        self._table.resizeColumnsToContents()

    def _save_personal(self) -> None:
        """Save educations back to personal.yaml."""
        try:
            data = read_yaml(PERSONAL_FILE)
            if data:
                personal = PersonalInfo.from_dict(data)
                personal.education = self._educations
                write_yaml(PERSONAL_FILE, personal.to_dict())
        except Exception as e:
            QMessageBox.warning(self, "Erreur", f"Impossible de sauvegarder: {e}")

    def _on_add(self) -> None:
        """Open dialog to add a new education entry."""
        dialog = EducationFormDialog(parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            edu = dialog.get_education()
            if edu:
                self._educations.append(edu)
                self._save_personal()
                self.refresh()

    def _on_edit(self) -> None:
        """Open dialog to edit the selected education entry."""
        selected = self._table.selectedItems()
        if not selected:
            QMessageBox.information(self, "Info", "Sélectionnez une formation à modifier.")
            return
        row = selected[0].row()
        edu = self._educations[row]
        dialog = EducationFormDialog(education=edu, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            new_edu = dialog.get_education()
            if new_edu:
                self._educations[row] = new_edu
                self._save_personal()
                self.refresh()

    def _on_delete(self) -> None:
        """Delete the selected education entry after confirmation."""
        selected = self._table.selectedItems()
        if not selected:
            QMessageBox.information(self, "Info", "Sélectionnez une formation à supprimer.")
            return
        row = selected[0].row()
        edu = self._educations[row]
        reply = QMessageBox.question(
            self,
            "Confirmer",
            f"Supprimer '{edu.degree} à {edu.institution}' ?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._educations.pop(row)
            self._save_personal()
            self.refresh()

    def get_educations(self) -> List[Education]:
        """Return the current list of education entries."""
        return list(self._educations)
