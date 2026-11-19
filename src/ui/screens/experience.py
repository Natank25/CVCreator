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

from src.models.personal import Experience, PersonalInfo
from src.utils.file_io import read_yaml, write_yaml
from src.utils.dates import format_date_display, calculate_duration
from src.ui.widgets.experience_form import ExperienceFormDialog
from src.cli.options import PERSONAL_FILE


class ExperienceScreen(QWidget):
    """Screen for managing experience entries."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._experiences: List[Experience] = []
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
        self._table.setColumnCount(5)
        self._table.setHorizontalHeaderLabels([
            "Poste", "Entreprise", "Période", "Durée", "Description"
        ])
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        scroll.setWidget(self._table)
        layout.addWidget(scroll)

    def refresh(self) -> None:
        """Reload experience entries from personal.yaml."""
        try:
            data = read_yaml(PERSONAL_FILE)
            if data:
                personal = PersonalInfo.from_dict(data)
                self._experiences = personal.experience or []
            else:
                self._experiences = []
        except Exception as e:
            QMessageBox.warning(self, "Erreur", f"Impossible de charger les expériences: {e}")
            return
        self._update_table()

    def _update_table(self) -> None:
        """Update the table with current experience entries."""
        self._table.setRowCount(len(self._experiences))
        for i, exp in enumerate(self._experiences):
            self._table.setItem(i, 0, QTableWidgetItem(exp.position))
            self._table.setItem(i, 1, QTableWidgetItem(exp.company))
            start_display = format_date_display(exp.start_date) if exp.start_date else ""
            end_display = format_date_display(exp.end_date) if exp.end_date else "Présent"
            period = f"{start_display} – {end_display}" if start_display else "—"
            self._table.setItem(i, 2, QTableWidgetItem(period))
            duration = calculate_duration(exp.start_date, exp.end_date)
            self._table.setItem(i, 3, QTableWidgetItem(duration))
            desc = exp.description[:50] + "..." if len(exp.description) > 50 else exp.description
            self._table.setItem(i, 4, QTableWidgetItem(desc))
        self._table.resizeColumnsToContents()

    def _save_personal(self) -> None:
        """Save experiences back to personal.yaml."""
        try:
            data = read_yaml(PERSONAL_FILE)
            if data:
                personal = PersonalInfo.from_dict(data)
                personal.experience = self._experiences
                write_yaml(PERSONAL_FILE, personal.to_dict())
        except Exception as e:
            QMessageBox.warning(self, "Erreur", f"Impossible de sauvegarder: {e}")

    def _on_add(self) -> None:
        """Open dialog to add a new experience entry."""
        dialog = ExperienceFormDialog(parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            exp = dialog.get_experience()
            if exp:
                self._experiences.append(exp)
                self._save_personal()
                self.refresh()

    def _on_edit(self) -> None:
        """Open dialog to edit the selected experience entry."""
        selected = self._table.selectedItems()
        if not selected:
            QMessageBox.information(self, "Info", "Sélectionnez une expérience à modifier.")
            return
        row = selected[0].row()
        exp = self._experiences[row]
        dialog = ExperienceFormDialog(experience=exp, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            new_exp = dialog.get_experience()
            if new_exp:
                self._experiences[row] = new_exp
                self._save_personal()
                self.refresh()

    def _on_delete(self) -> None:
        """Delete the selected experience entry after confirmation."""
        selected = self._table.selectedItems()
        if not selected:
            QMessageBox.information(self, "Info", "Sélectionnez une expérience à supprimer.")
            return
        row = selected[0].row()
        exp = self._experiences[row]
        reply = QMessageBox.question(
            self,
            "Confirmer",
            f"Supprimer '{exp.position} chez {exp.company}' ?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._experiences.pop(row)
            self._save_personal()
            self.refresh()

    def get_experiences(self) -> List[Experience]:
        """Return the current list of experience entries."""
        return list(self._experiences)
