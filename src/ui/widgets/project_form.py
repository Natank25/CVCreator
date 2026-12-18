from __future__ import annotations

from typing import Dict, List, Optional

from PyQt6.QtGui import QIntValidator
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QRadioButton,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.models.project import Project
from src.ui.widgets.form_style import style_form_labels
from src.ui.widgets.tag_input import TagInputWidget
from src.ui.widgets.window_sizing import set_default_window_size
from src.utils.dates import (
    MONTHS_DISPLAY_THRESHOLD_WEEKS,
    months_to_weeks,
    validate_date_format,
    weeks_to_months,
)


class ProjectFormDialog(QDialog):
    """Dialog for adding or editing a project."""

    def __init__(
        self,
        project: Optional[Project] = None,
        existing_tags: Optional[List[str]] = None,
        parent=None,
    ):
        super().__init__(parent)
        self._project = project
        self._existing_tags = existing_tags or []
        self._result: Optional[Project] = None
        self._setup_ui()
        if project:
            self._fill_form()

    def _setup_ui(self) -> None:
        """Set up the dialog UI."""
        title = "Modifier le Projet" if self._project else "Nouveau Projet"
        self.setWindowTitle(title)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        # Scroll area for form
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_widget = QWidget()
        form_layout = QFormLayout(scroll_widget)
        form_layout.setSpacing(12)

        # Title
        self._title_input = QLineEdit()
        self._title_input.setPlaceholderText("Ex: Mon Super Projet")
        form_layout.addRow("Titre *:", self._title_input)

        # Description
        self._desc_input = QTextEdit()
        self._desc_input.setPlaceholderText("Résumé du projet en une phrase...")
        self._desc_input.setMinimumHeight(70)
        form_layout.addRow("Description *:", self._desc_input)

        # Highlights (one bullet point per line)
        self._highlights_input = QTextEdit()
        self._highlights_input.setAcceptRichText(False)
        self._highlights_input.setPlaceholderText(
            "Un point par ligne : votre rôle, ce que vous avez réalisé, un résultat chiffré..."
        )
        self._highlights_input.setMinimumHeight(100)
        form_layout.addRow("Points clés:", self._highlights_input)

        self._member_count_input = QLineEdit()
        self._member_count_input.setPlaceholderText("Ex: 4 (laisser vide si inconnu)")
        self._member_count_input.setValidator(QIntValidator(1, 2147483647, self._member_count_input))
        form_layout.addRow("Nombre de membres:", self._member_count_input)

        # Time spent, entered in weeks or months and stored in weeks
        duration_layout = QHBoxLayout()
        duration_layout.setSpacing(12)
        self._duration_input = QLineEdit()
        self._duration_input.setPlaceholderText("Ex: 6 (laisser vide si inconnu)")
        self._duration_input.setValidator(QIntValidator(1, 9999, self._duration_input))
        self._duration_unit = QComboBox()
        self._duration_unit.addItem("semaines", "weeks")
        self._duration_unit.addItem("mois", "months")
        duration_layout.addWidget(self._duration_input, 1)
        duration_layout.addWidget(self._duration_unit)
        form_layout.addRow("Durée:", duration_layout)

        # Technologies
        self._tech_input = QLineEdit()
        self._tech_input.setPlaceholderText("Python, Flask, PostgreSQL (séparés par des virgules)")
        form_layout.addRow("Technologies:", self._tech_input)

        # Tags
        self._tag_widget = TagInputWidget(existing_tags=self._existing_tags)
        form_layout.addRow("Étiquettes:", self._tag_widget)

        # Dates
        date_layout = QHBoxLayout()
        date_layout.setSpacing(12)
        self._start_date_input = QLineEdit()
        self._start_date_input.setPlaceholderText("JJ-MM-AAAA ou MM-AAAA")
        self._end_date_input = QLineEdit()
        self._end_date_input.setPlaceholderText("JJ-MM-AAAA ou MM-AAAA (vide si en cours)")
        date_layout.addWidget(QLabel("Début:"))
        date_layout.addWidget(self._start_date_input, 1)
        date_layout.addWidget(QLabel("Fin:"))
        date_layout.addWidget(self._end_date_input, 1)
        form_layout.addRow("Dates:", date_layout)

        # Links
        links_layout = QHBoxLayout()
        links_layout.setSpacing(12)
        self._github_input = QLineEdit()
        self._github_input.setPlaceholderText("https://github.com/...")
        self._demo_input = QLineEdit()
        self._demo_input.setPlaceholderText("https://demo...")
        links_layout.addWidget(QLabel("GitHub:"))
        links_layout.addWidget(self._github_input, 1)
        links_layout.addWidget(QLabel("Démo:"))
        links_layout.addWidget(self._demo_input, 1)
        form_layout.addRow("Liens:", links_layout)

        # Project type
        type_layout = QHBoxLayout()
        type_layout.setSpacing(20)
        self._type_personal = QRadioButton("Personnel")
        self._type_academic = QRadioButton("Académique")
        self._type_personal.setChecked(True)
        type_layout.addWidget(self._type_personal)
        type_layout.addWidget(self._type_academic)
        form_layout.addRow("Type:", type_layout)

        style_form_labels(form_layout, self._title_input)
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)

        # Buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        set_default_window_size(self, 720, 780, 640, 700)

    def _fill_form(self) -> None:
        """Fill form fields with existing project data."""
        if self._project is None:
            return
        self._title_input.setText(self._project.title)
        self._desc_input.setPlainText(self._project.description)
        self._highlights_input.setPlainText("\n".join(self._project.highlights))
        if self._project.member_count is not None:
            self._member_count_input.setText(str(self._project.member_count))
        weeks = self._project.duration_weeks
        if weeks is not None:
            months = weeks_to_months(weeks)
            # Show months only when they convert back to the same stored weeks.
            if weeks >= MONTHS_DISPLAY_THRESHOLD_WEEKS and months_to_weeks(months) == weeks:
                self._duration_input.setText(str(months))
                self._duration_unit.setCurrentIndex(self._duration_unit.findData("months"))
            else:
                self._duration_input.setText(str(weeks))
        self._tech_input.setText(", ".join(self._project.technologies))
        self._tag_widget.set_tags(self._project.tags)
        self._start_date_input.setText(self._project.start_date or "")
        self._end_date_input.setText(self._project.end_date or "")
        if self._project.links:
            self._github_input.setText(self._project.links.get("github", ""))
            self._demo_input.setText(self._project.links.get("demo", ""))
        if self._project.project_type == "academic":
            self._type_academic.setChecked(True)
        else:
            self._type_personal.setChecked(True)

    def _on_accept(self) -> None:
        """Validate and accept the dialog."""
        title = self._title_input.text().strip()
        if not title:
            QMessageBox.warning(self, "Erreur", "Le titre est obligatoire.")
            return

        description = self._desc_input.toPlainText().strip()
        if not description:
            QMessageBox.warning(self, "Erreur", "La description est obligatoire.")
            return

        member_count_text = self._member_count_input.text().strip()
        member_count = int(member_count_text) if member_count_text else None
        if member_count is not None and member_count < 1:
            QMessageBox.warning(self, "Erreur", "Le nombre de membres doit être un entier positif.")
            return

        duration_text = self._duration_input.text().strip()
        duration_weeks: Optional[int] = None
        if duration_text:
            duration_value = int(duration_text)
            if duration_value < 1:
                QMessageBox.warning(self, "Erreur", "La durée doit être un entier positif.")
                return
            if self._duration_unit.currentData() == "months":
                duration_weeks = months_to_weeks(duration_value)
            else:
                duration_weeks = duration_value

        start_date = self._start_date_input.text().strip()
        if start_date and not validate_date_format(start_date):
            QMessageBox.warning(self, "Erreur", "Format de date invalide. Utilisez JJ-MM-AAAA ou MM-AAAA.")
            return

        end_date = self._end_date_input.text().strip()
        if end_date and not validate_date_format(end_date):
            QMessageBox.warning(self, "Erreur", "Format de date invalide. Utilisez JJ-MM-AAAA ou MM-AAAA.")
            return

        highlights = [
            line.strip()
            for line in self._highlights_input.toPlainText().splitlines()
            if line.strip()
        ]

        technologies = [
            t.strip() for t in self._tech_input.text().split(",") if t.strip()
        ]
        tags = self._tag_widget.get_tags()

        links: Dict[str, str] = {}
        github = self._github_input.text().strip()
        if github:
            links["github"] = github
        demo = self._demo_input.text().strip()
        if demo:
            links["demo"] = demo

        project_type = "academic" if self._type_academic.isChecked() else "personal"

        self._result = Project(
            title=title,
            description=description,
            highlights=highlights,
            technologies=technologies,
            tags=tags,
            start_date=start_date,
            end_date=end_date if end_date else None,
            links=links,
            project_type=project_type,
            member_count=member_count,
            duration_weeks=duration_weeks,
        )
        self.accept()

    def get_project(self) -> Optional[Project]:
        """Return the project dataclass if accepted."""
        return self._result
