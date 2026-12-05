from __future__ import annotations

from typing import Optional

from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QMessageBox,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.models.personal import Education
from src.ui.widgets.form_style import style_form_labels
from src.ui.widgets.window_sizing import set_default_window_size
from src.utils.dates import validate_date_format


class EducationFormDialog(QDialog):
    """Dialog for adding or editing an education entry."""

    def __init__(
        self,
        education: Optional[Education] = None,
        parent=None,
    ):
        super().__init__(parent)
        self._education = education
        self._result: Optional[Education] = None
        self._setup_ui()
        if education:
            self._fill_form()

    def _setup_ui(self) -> None:
        """Set up the dialog UI."""
        title = "Modifier la Formation" if self._education else "Nouvelle Formation"
        self.setWindowTitle(title)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_widget = QWidget()
        form_layout = QFormLayout(scroll_widget)
        form_layout.setSpacing(12)

        self._institution_input = QLineEdit()
        self._institution_input.setPlaceholderText("Ex: EPITECH Paris")
        form_layout.addRow("Établissement *:", self._institution_input)

        self._degree_input = QLineEdit()
        self._degree_input.setPlaceholderText("Ex: RNCP Niveau 7")
        form_layout.addRow("Diplôme *:", self._degree_input)

        self._start_date_input = QLineEdit()
        self._start_date_input.setPlaceholderText("JJ-MM-AAAA ou MM-AAAA")
        form_layout.addRow("Date de début:", self._start_date_input)

        self._end_date_input = QLineEdit()
        self._end_date_input.setPlaceholderText("JJ-MM-AAAA ou MM-AAAA (vide si en cours)")
        form_layout.addRow("Date de fin:", self._end_date_input)

        self._desc_input = QTextEdit()
        self._desc_input.setPlaceholderText("Méthodologie, détails du programme...")
        self._desc_input.setMaximumHeight(80)
        form_layout.addRow("Description:", self._desc_input)

        style_form_labels(form_layout, self._institution_input)
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        set_default_window_size(self, 640, 560, 560, 480)

    def _fill_form(self) -> None:
        """Fill form fields with existing education data."""
        if self._education is None:
            return
        self._institution_input.setText(self._education.institution)
        self._degree_input.setText(self._education.degree)
        self._start_date_input.setText(self._education.start_date or "")
        self._end_date_input.setText(self._education.end_date or "")
        self._desc_input.setPlainText(self._education.description or "")

    def _on_accept(self) -> None:
        """Validate and accept the dialog."""
        institution = self._institution_input.text().strip()
        if not institution:
            QMessageBox.warning(self, "Erreur", "L'établissement est obligatoire.")
            return

        degree = self._degree_input.text().strip()
        if not degree:
            QMessageBox.warning(self, "Erreur", "Le diplôme est obligatoire.")
            return

        start_date = self._start_date_input.text().strip()
        if start_date and not validate_date_format(start_date):
            QMessageBox.warning(self, "Erreur", "Format de date invalide. Utilisez JJ-MM-AAAA ou MM-AAAA.")
            return

        end_date = self._end_date_input.text().strip()
        if end_date and not validate_date_format(end_date):
            QMessageBox.warning(self, "Erreur", "Format de date invalide. Utilisez JJ-MM-AAAA ou MM-AAAA.")
            return

        self._result = Education(
            institution=institution,
            degree=degree,
            start_date=start_date,
            end_date=end_date,
            description=self._desc_input.toPlainText().strip(),
        )
        self.accept()

    def get_education(self) -> Optional[Education]:
        """Return the Education dataclass if accepted."""
        return self._result
