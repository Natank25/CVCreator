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

from src.models.personal import Experience
from src.ui.widgets.form_style import style_form_labels
from src.ui.widgets.window_sizing import set_default_window_size
from src.utils.dates import validate_date_format


class ExperienceFormDialog(QDialog):
    """Dialog for adding or editing an experience entry."""

    def __init__(
        self,
        experience: Optional[Experience] = None,
        parent=None,
    ):
        super().__init__(parent)
        self._experience = experience
        self._result: Optional[Experience] = None
        self._setup_ui()
        if experience:
            self._fill_form()

    def _setup_ui(self) -> None:
        """Set up the dialog UI."""
        title = "Modifier l'Expérience" if self._experience else "Nouvelle Expérience"
        self.setWindowTitle(title)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_widget = QWidget()
        form_layout = QFormLayout(scroll_widget)
        form_layout.setSpacing(12)

        self._company_input = QLineEdit()
        self._company_input.setPlaceholderText("Ex: Entreprise SA")
        form_layout.addRow("Entreprise *:", self._company_input)

        self._position_input = QLineEdit()
        self._position_input.setPlaceholderText("Ex: Développeur Python")
        form_layout.addRow("Poste *:", self._position_input)

        self._start_date_input = QLineEdit()
        self._start_date_input.setPlaceholderText("JJ-MM-AAAA ou MM-AAAA")
        form_layout.addRow("Date de début:", self._start_date_input)

        self._end_date_input = QLineEdit()
        self._end_date_input.setPlaceholderText("JJ-MM-AAAA ou MM-AAAA (vide si en cours)")
        form_layout.addRow("Date de fin:", self._end_date_input)

        self._desc_input = QTextEdit()
        self._desc_input.setPlaceholderText("Description des responsabilités...")
        self._desc_input.setMaximumHeight(80)
        form_layout.addRow("Description:", self._desc_input)

        style_form_labels(form_layout, self._company_input)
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
        """Fill form fields with existing experience data."""
        if self._experience is None:
            return
        self._company_input.setText(self._experience.company)
        self._position_input.setText(self._experience.position)
        self._start_date_input.setText(self._experience.start_date or "")
        self._end_date_input.setText(self._experience.end_date or "")
        self._desc_input.setPlainText(self._experience.description or "")

    def _on_accept(self) -> None:
        """Validate and accept the dialog."""
        company = self._company_input.text().strip()
        if not company:
            QMessageBox.warning(self, "Erreur", "L'entreprise est obligatoire.")
            return

        position = self._position_input.text().strip()
        if not position:
            QMessageBox.warning(self, "Erreur", "Le poste est obligatoire.")
            return

        start_date = self._start_date_input.text().strip()
        if start_date and not validate_date_format(start_date):
            QMessageBox.warning(self, "Erreur", "Format de date invalide. Utilisez JJ-MM-AAAA ou MM-AAAA.")
            return

        end_date = self._end_date_input.text().strip()
        if end_date and not validate_date_format(end_date):
            QMessageBox.warning(self, "Erreur", "Format de date invalide. Utilisez JJ-MM-AAAA ou MM-AAAA.")
            return

        self._result = Experience(
            company=company,
            position=position,
            start_date=start_date,
            end_date=end_date,
            description=self._desc_input.toPlainText().strip(),
        )
        self.accept()

    def get_experience(self) -> Optional[Experience]:
        """Return the Experience dataclass if accepted."""
        return self._result
