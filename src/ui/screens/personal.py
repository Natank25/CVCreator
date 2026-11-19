from __future__ import annotations

from typing import Dict, List

from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFormLayout,
    QLineEdit,
    QMessageBox,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.models.personal import PersonalInfo
from src.utils.file_io import read_yaml, write_yaml
from src.cli.options import PERSONAL_FILE
from PyQt6.QtCore import Qt


class PersonalScreen(QWidget):
    """Screen for editing personal info (name, contact, summary, skills)."""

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
        form_layout = QFormLayout(scroll_widget)
        form_layout.setSpacing(14)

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

        self._skills_input = QLineEdit()
        self._skills_input.setPlaceholderText("Python, JavaScript, Docker (séparés par des virgules)")
        form_layout.addRow("Compétences:", self._skills_input)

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
            data = read_yaml(PERSONAL_FILE)
            if data:
                self._personal = PersonalInfo.from_dict(data)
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
        self._skills_input.setText(", ".join(self._personal.skills or []))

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

        skills_raw = self._skills_input.text().strip()
        skills = [s.strip() for s in skills_raw.split(",") if s.strip()] if skills_raw else []

        if self._personal is not None:
            self._personal.name = name
            self._personal.contact = contact
            self._personal.summary = self._summary_input.toPlainText().strip()
            self._personal.skills = skills
            write_yaml(PERSONAL_FILE, self._personal.to_dict())
            QMessageBox.information(self, "Succès", "Informations personnelles enregistrées.")
        else:
            self._personal = PersonalInfo(
                name=name,
                contact=contact,
                summary=self._summary_input.toPlainText().strip(),
                skills=skills,
                education=[],
                experience=[],
            )
            write_yaml(PERSONAL_FILE, self._personal.to_dict())
            QMessageBox.information(self, "Succès", "Informations personnelles enregistrées.")

    def get_personal(self) -> PersonalInfo | None:
        """Return the current personal info."""
        return self._personal
