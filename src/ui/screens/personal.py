from __future__ import annotations

from dataclasses import replace
from typing import Dict, List

from PyQt6.QtWidgets import (
    QAbstractItemView,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.models.personal import PersonalInfo
from src.paths import PERSONAL_FILE
from src.services.personal_service import PersonalService
from src.ui.widgets.entity_table import apply_table_style
from src.ui.widgets.form_style import style_form_labels


class PersonalScreen(QWidget):
    """Screen for editing personal info, including languages and interests."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._personal: PersonalInfo | None = None
        self._setup_ui()
        self.refresh()

    def _setup_ui(self) -> None:
        """Set up the screen UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Section title
        title = QLabel("Informations Personnelles")
        title.setObjectName("section_title")
        layout.addWidget(title)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)
        scroll_layout.setContentsMargins(0, 0, 12, 0)
        form_layout = QFormLayout()
        form_layout.setHorizontalSpacing(20)
        form_layout.setVerticalSpacing(14)
        scroll_layout.addLayout(form_layout)
        scroll_layout.addStretch()

        self._name_input = QLineEdit()
        self._name_input.setPlaceholderText("Prénom Nom")
        form_layout.addRow("Nom:", self._name_input)

        contact_layout = QHBoxLayout()
        contact_layout.setSpacing(12)
        self._email_input = QLineEdit()
        self._email_input.setPlaceholderText("email@exemple.com")
        self._phone_input = QLineEdit()
        self._phone_input.setPlaceholderText("+33 6 12 34 56 78")
        contact_layout.addWidget(self._email_input, 1)
        contact_layout.addWidget(self._phone_input, 1)
        form_layout.addRow("Email / Téléphone:", contact_layout)

        address_layout = QHBoxLayout()
        address_layout.setSpacing(12)
        self._address_input = QLineEdit()
        self._address_input.setPlaceholderText("Adresse")
        self._linkedin_input = QLineEdit()
        self._linkedin_input.setPlaceholderText("https://linkedin.com/in/...")
        address_layout.addWidget(self._address_input, 1)
        address_layout.addWidget(self._linkedin_input, 1)
        form_layout.addRow("Adresse / LinkedIn:", address_layout)

        self._summary_input = QTextEdit()
        self._summary_input.setPlaceholderText("Résumé professionnel...")
        self._summary_input.setMaximumHeight(120)
        form_layout.addRow("Résumé:", self._summary_input)

        self._languages_input = QLineEdit()
        self._languages_input.setPlaceholderText("Français, Anglais")
        form_layout.addRow("Langues:", self._languages_input)

        self._interests_input = QLineEdit()
        self._interests_input.setPlaceholderText("Lecture, randonnée")
        form_layout.addRow("Centres d’intérêt:", self._interests_input)

        skills_widget = QWidget()
        skills_layout = QVBoxLayout(skills_widget)
        skills_layout.setContentsMargins(0, 0, 0, 0)
        self._skill_sections_table = QTableWidget(0, 2)
        self._skill_sections_table.setHorizontalHeaderLabels(
            ["Sous-section", "Compétences (séparées par des virgules)"]
        )
        self._skill_sections_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.ResizeToContents
        )
        self._skill_sections_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )
        apply_table_style(self._skill_sections_table)
        self._skill_sections_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self._skill_sections_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self._skill_sections_table.setMinimumHeight(120)
        self._skill_sections_table.setSizeAdjustPolicy(
            QAbstractItemView.SizeAdjustPolicy.AdjustToContents
        )
        skills_layout.addWidget(self._skill_sections_table)

        skill_buttons_layout = QHBoxLayout()
        self._add_skill_section_btn = QPushButton("Ajouter une sous-section")
        self._add_skill_section_btn.clicked.connect(
            lambda checked=False: self._add_skill_section()
        )
        self._remove_skill_section_btn = QPushButton("Supprimer la sous-section")
        self._remove_skill_section_btn.clicked.connect(self._remove_skill_section)
        skill_buttons_layout.addWidget(self._add_skill_section_btn)
        skill_buttons_layout.addWidget(self._remove_skill_section_btn)
        skill_buttons_layout.addStretch()
        skills_layout.addLayout(skill_buttons_layout)
        form_layout.addRow("Compétences:", skills_widget)

        style_form_labels(form_layout, self._name_input)

        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)

        # Save button
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self._save_btn = QPushButton("💾  Enregistrer")
        self._save_btn.setObjectName("primary")
        self._save_btn.clicked.connect(self._on_save)
        btn_layout.addWidget(self._save_btn)
        layout.addLayout(btn_layout)

    def refresh(self) -> None:
        """Reload personal info from file."""
        try:
            personal = PersonalService(PERSONAL_FILE).load_optional()
            if personal is not None:
                self._personal = personal
                self._fill_form()
        except Exception as e:
            QMessageBox.warning(self, "Erreur", f"Impossible de charger les infos: {e}")

    def _fill_form(self) -> None:
        """Fill form fields with personal data."""
        if self._personal is None:
            return
        self._name_input.setText(self._personal.name)
        contact = self._personal.contact or {}
        self._email_input.setText(contact.get("email", ""))
        self._phone_input.setText(contact.get("phone", ""))
        self._address_input.setText(contact.get("address", ""))
        self._linkedin_input.setText(contact.get("linkedin", ""))
        self._summary_input.setPlainText(self._personal.summary or "")
        self._languages_input.setText(", ".join(self._personal.languages))
        self._interests_input.setText(", ".join(self._personal.interests))
        self._skill_sections_table.setRowCount(0)
        for section, skills in self._personal.skills.items():
            self._add_skill_section(section, skills)

    def _add_skill_section(
        self, section: str = "", skills: List[str] | None = None
    ) -> None:
        """Add an editable skill subsection row."""
        row = self._skill_sections_table.rowCount()
        self._skill_sections_table.insertRow(row)
        self._skill_sections_table.setItem(row, 0, QTableWidgetItem(section))
        self._skill_sections_table.setItem(
            row, 1, QTableWidgetItem(", ".join(skills or []))
        )

    def _remove_skill_section(self) -> None:
        """Remove the selected skill subsection row."""
        rows = {index.row() for index in self._skill_sections_table.selectedIndexes()}
        for row in sorted(rows, reverse=True):
            self._skill_sections_table.removeRow(row)

    def _get_skill_sections(self) -> Dict[str, List[str]] | None:
        """Collect non-empty skill subsections from the form."""
        sections: Dict[str, List[str]] = {}
        for row in range(self._skill_sections_table.rowCount()):
            section_item = self._skill_sections_table.item(row, 0)
            skills_item = self._skill_sections_table.item(row, 1)
            section = section_item.text().strip() if section_item else ""
            if not section:
                continue
            if section.casefold() in {name.casefold() for name in sections}:
                QMessageBox.warning(
                    self, "Erreur", "Les noms des sous-sections doivent être uniques."
                )
                return None
            skills_raw = skills_item.text() if skills_item else ""
            skills = [skill.strip() for skill in skills_raw.split(",") if skill.strip()]
            if skills:
                sections[section] = skills
        return sections

    @staticmethod
    def _get_list_values(value: str) -> List[str]:
        """Collect comma-separated, non-empty values from a form field."""
        return [item.strip() for item in value.split(",") if item.strip()]

    def _on_save(self) -> None:
        """Save personal info to file."""
        name = self._name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Erreur", "Le nom est obligatoire.")
            return

        contact: Dict[str, str] = {}
        email = self._email_input.text().strip()
        if email:
            contact["email"] = email
        phone = self._phone_input.text().strip()
        if phone:
            contact["phone"] = phone
        address = self._address_input.text().strip()
        if address:
            contact["address"] = address
        linkedin = self._linkedin_input.text().strip()
        if linkedin:
            contact["linkedin"] = linkedin

        skills = self._get_skill_sections()
        if skills is None:
            return

        service = PersonalService(PERSONAL_FILE)
        try:
            # Reload so education/experience edited on other screens are kept.
            current = service.load_optional()
        except Exception as e:
            QMessageBox.warning(
                self, "Erreur",
                f"Impossible de relire les informations existantes, rien n'a été enregistré: {e}",
            )
            return

        updated = replace(
            current or PersonalInfo(name=name),
            name=name,
            contact=contact,
            summary=self._summary_input.toPlainText().strip(),
            skills=skills,
            languages=self._get_list_values(self._languages_input.text()),
            interests=self._get_list_values(self._interests_input.text()),
        )
        try:
            service.save(updated)
        except OSError as e:
            QMessageBox.warning(self, "Erreur", f"Impossible d'enregistrer: {e}")
            return
        self._personal = updated
        QMessageBox.information(self, "Succès", "Informations personnelles enregistrées.")

    def get_personal(self) -> PersonalInfo | None:
        """Return the current personal info."""
        return self._personal
