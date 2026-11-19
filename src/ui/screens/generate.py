from __future__ import annotations

import os
from typing import List

from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal

from src.models.project import Project
from src.models.personal import PersonalInfo
from src.services.project_service import ProjectService
from src.services.filter_service import FilterService
from src.services.template_service import TemplateService
from src.services.export_service import ExportService
from src.utils.file_io import read_yaml
from src.cli.options import PERSONAL_FILE, TEMPLATES_DIR_PATH, CONFIGS_DIR_PATH


class ExportWorker(QThread):
    """Background worker for PDF/Markdown export."""

    finished = pyqtSignal(str)  # Success message
    error = pyqtSignal(str)     # Error message

    def __init__(self, export_service: ExportService, html_content: str, output_path: str, fmt: str):
        super().__init__()
        self._export_service = export_service
        self._html_content = html_content
        self._output_path = output_path
        self._fmt = fmt

    def run(self) -> None:
        try:
            if self._fmt == "pdf":
                self._export_service.export_to_pdf(self._html_content, self._output_path)
            else:
                self._export_service.export_to_markdown(self._html_content, self._output_path)
            self.finished.emit(f"CV exporté vers {self._output_path}")
        except Exception as e:
            self.error.emit(f"Erreur d'export: {e}")


class GenerateScreen(QWidget):
    """Screen for CV generation with project selection, template choice, and export."""

    def __init__(self, project_service: ProjectService, parent=None):
        super().__init__(parent)
        self._project_service = project_service
        self._filter_service = FilterService()
        self._template_service = TemplateService(TEMPLATES_DIR_PATH)
        self._export_service = ExportService()
        self._projects: List[Project] = []
        self._checkboxes: List[QCheckBox] = []
        self._worker: ExportWorker | None = None
        self._setup_ui()
        self.refresh()

    def _setup_ui(self) -> None:
        """Set up the screen UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Section title
        title = QLabel("Générer un CV")
        title.setObjectName("section_title")
        layout.addWidget(title)

        # Project selection controls
        sel_layout = QHBoxLayout()
        sel_layout.setSpacing(8)

        self._select_all_btn = QPushButton("✓  Tout sélectionner")
        self._select_all_btn.clicked.connect(self._select_all)
        sel_layout.addWidget(self._select_all_btn)

        self._clear_all_btn = QPushButton("✗  Tout désélectionner")
        self._clear_all_btn.clicked.connect(self._clear_all)
        sel_layout.addWidget(self._clear_all_btn)

        self._filter_by_tag_btn = QPushButton("🏷️  Filtrer par étiquette")
        self._filter_by_tag_btn.clicked.connect(self._filter_by_tag)
        sel_layout.addWidget(self._filter_by_tag_btn)

        self._show_all_btn = QPushButton("🔄  Tout afficher")
        self._show_all_btn.clicked.connect(self.refresh)
        sel_layout.addWidget(self._show_all_btn)

        layout.addLayout(sel_layout)

        # Project list
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_widget = QWidget()
        self._project_layout = QVBoxLayout(scroll_widget)
        self._project_layout.setContentsMargins(8, 8, 8, 8)
        self._project_layout.setSpacing(6)
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)

        # Template and format selection
        options_layout = QHBoxLayout()
        options_layout.setSpacing(12)

        self._template_label = QLabel("Modèle:")
        options_layout.addWidget(self._template_label)

        self._template_combo = QComboBox()
        self._load_templates()
        options_layout.addWidget(self._template_combo)

        options_layout.addSpacing(24)

        self._format_label = QLabel("Format:")
        options_layout.addWidget(self._format_label)

        self._format_combo = QComboBox()
        self._format_combo.addItem("PDF", "pdf")
        self._format_combo.addItem("Markdown", "markdown")
        options_layout.addWidget(self._format_combo)

        options_layout.addStretch()

        layout.addLayout(options_layout)

        # Generate button
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self._generate_btn = QPushButton("📄  Générer le CV")
        self._generate_btn.setObjectName("primary")
        self._generate_btn.clicked.connect(self._on_generate)
        btn_layout.addWidget(self._generate_btn)
        layout.addLayout(btn_layout)

        # Status label
        self._status_label = QLabel("")
        self._status_label.setObjectName("status")
        layout.addWidget(self._status_label)

    def refresh(self) -> None:
        """Reload projects and rebuild checkbox list."""
        try:
            self._projects = self._project_service.list_projects()
        except Exception as e:
            QMessageBox.warning(self, "Erreur", f"Impossible de charger les projets: {e}")
            return
        self._build_project_list(self._projects)

    def _build_project_list(self, projects: List[Project]) -> None:
        """Build the checkbox list for project selection."""
        # Clear existing
        for i in reversed(range(self._project_layout.count())):
            widget = self._project_layout.itemAt(i).widget()
            if widget is not None:
                widget.deleteLater()
        self._checkboxes = []

        if not projects:
            label = QLabel("Aucun projet trouvé. Ajoutez des projets d'abord.")
            self._project_layout.addWidget(label)
            return

        for project in projects:
            cb = QCheckBox(project.title)
            cb.setChecked(True)  # Default: all selected
            self._project_layout.addWidget(cb)
            self._checkboxes.append(cb)

    def _load_templates(self) -> None:
        """Load available templates into the combo box."""
        self._template_combo.clear()
        try:
            templates = self._template_service.list_templates()
            for t in templates:
                self._template_combo.addItem(t, t)
        except Exception:
            self._template_combo.addItem("minimal", "minimal")

    def _select_all(self) -> None:
        """Select all projects."""
        for cb in self._checkboxes:
            cb.setChecked(True)

    def _clear_all(self) -> None:
        """Deselect all projects."""
        for cb in self._checkboxes:
            cb.setChecked(False)

    def _filter_by_tag(self) -> None:
        """Filter projects by tag input."""
        all_tags = list(set(tag for p in self._projects for tag in p.tags))
        if not all_tags:
            QMessageBox.information(self, "Info", "Aucune étiquette disponible.")
            return
        tag, ok = QInputDialog.getText(self, "Filtrer par étiquette", "Entrez une étiquette:", text="")
        if ok and tag:
            filtered = self._filter_service.filter_by_tags(self._projects, [tag.strip().lower()])
            self._build_project_list(filtered)

    def _get_selected_projects(self) -> List[Project]:
        """Get projects that are checked."""
        selected = []
        for i, cb in enumerate(self._checkboxes):
            if cb.isChecked() and i < len(self._projects):
                selected.append(self._projects[i])
        return selected

    def _load_personal(self) -> PersonalInfo | None:
        """Load personal info from file."""
        try:
            data = read_yaml(PERSONAL_FILE)
            if data:
                return PersonalInfo.from_dict(data)
        except Exception:
            pass
        return None

    def _on_generate(self) -> None:
        """Generate and export the CV."""
        selected = self._get_selected_projects()
        if not selected:
            QMessageBox.warning(self, "Erreur", "Sélectionnez au moins un projet.")
            return

        personal = self._load_personal()
        if personal is None:
            QMessageBox.warning(self, "Erreur", "Aucune information personnelle trouvée. Remplissez vos informations d'abord.")
            return

        template_name = self._template_combo.currentData()
        fmt = self._format_combo.currentData()

        # Ask for output path
        filter_text = "PDF (*.pdf)" if fmt == "pdf" else "Markdown (*.md)"
        default_name = f"cv.{fmt}"
        output_path, _ = QFileDialog.getSaveFileName(
            self,
            "Enregistrer le CV",
            default_name,
            filter_text,
        )
        if not output_path:
            return

        self._status_label.setText("Génération en cours...")
        self._generate_btn.setEnabled(False)

        try:
            html = self._template_service.render(template_name, personal, selected)
        except Exception as e:
            QMessageBox.warning(self, "Erreur", f"Erreur de rendu: {e}")
            self._status_label.setText("")
            self._generate_btn.setEnabled(True)
            return

        self._worker = ExportWorker(self._export_service, html, output_path, fmt)
        self._worker.finished.connect(self._on_export_success)
        self._worker.error.connect(self._on_export_error)
        self._worker.start()

    def _on_export_success(self, message: str) -> None:
        """Handle successful export."""
        self._status_label.setText(message)
        self._generate_btn.setEnabled(True)
        QMessageBox.information(self, "Succès", message)

    def _on_export_error(self, message: str) -> None:
        """Handle export error."""
        self._status_label.setText("")
        self._generate_btn.setEnabled(True)
        QMessageBox.warning(self, "Erreur", message)
