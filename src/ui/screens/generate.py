from __future__ import annotations

from typing import List

from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QPixmap, QPainter
from PyQt6.QtWidgets import QSizePolicy

from src.models.project import Project
from src.models.personal import PersonalInfo
from src.models.config import CVConfig
from src.services.project_service import ProjectService
from src.services.filter_service import FilterService
from src.services.template_service import TemplateService
from src.services.export_service import ExportService
from src.utils.file_io import list_yaml_files, read_yaml
from src.cli.options import CONFIGS_DIR_PATH, PERSONAL_FILE, TEMPLATES_DIR_PATH
from src.ui.widgets.window_sizing import set_default_window_size


# Debounce interval (ms)
PREVIEW_DEBOUNCE_MS = 300
# Left config panel width constraints
CONFIG_PANEL_MIN_WIDTH = 300
CONFIG_PANEL_MAX_WIDTH = 400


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
    """Screen for CV generation with project selection, template choice, live preview, and export."""

    def __init__(self, project_service: ProjectService, parent=None):
        super().__init__(parent)
        self._project_service = project_service
        self._filter_service = FilterService()
        self._template_service = TemplateService(TEMPLATES_DIR_PATH)
        self._export_service = ExportService()
        self._projects: List[Project] = []
        self._displayed_projects: List[Project] = []
        self._checkboxes: List[QCheckBox] = []
        self._active_config: CVConfig | None = None
        self._worker: ExportWorker | None = None
        self._preview_timer: QTimer | None = None
        self._first_show = True
        self._setup_ui()
        self._load_saved_configs()
        self.refresh()  # Loads projects and checkboxes, but preview waits for showEvent

    def _setup_ui(self) -> None:
        """Set up the screen UI with split-pane: config on left, preview on right."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Title bar
        title = QLabel("Générer un CV")
        title.setObjectName("section_title")
        title.setFixedHeight(44)
        title.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        title.setStyleSheet("padding-left: 24px;")
        layout.addWidget(title)

        # Main horizontal layout: left = config panel, right = preview panel
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        layout.addLayout(main_layout)

        # --- Left panel: configuration ---
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(24, 16, 16, 16)
        left_layout.setSpacing(12)

        # Template and format selection
        cfg_title = QLabel("Configuration")
        cfg_title.setObjectName("section_subtitle")
        cfg_title.setStyleSheet("font-weight: bold; font-size: 14px; margin-bottom: 4px;")
        left_layout.addWidget(cfg_title)

        options_layout = QHBoxLayout()
        options_layout.setSpacing(12)

        self._template_label = QLabel("Modèle:")
        options_layout.addWidget(self._template_label)

        self._template_combo = QComboBox()
        self._load_templates()
        self._template_combo.currentIndexChanged.connect(self._schedule_preview_update)
        options_layout.addWidget(self._template_combo)

        options_layout.addSpacing(24)

        self._format_label = QLabel("Format:")
        options_layout.addWidget(self._format_label)

        self._format_combo = QComboBox()
        self._format_combo.addItem("PDF", "pdf")
        self._format_combo.addItem("Markdown", "markdown")
        self._format_combo.currentIndexChanged.connect(self._schedule_preview_update)
        options_layout.addWidget(self._format_combo)

        options_layout.addStretch()
        left_layout.addLayout(options_layout)

        saved_config_layout = QHBoxLayout()
        saved_config_layout.addWidget(QLabel("Configuration enregistrée:"))
        self._saved_config_combo = QComboBox()
        self._saved_config_combo.currentIndexChanged.connect(self._on_saved_config_selected)
        saved_config_layout.addWidget(self._saved_config_combo, 1)
        left_layout.addLayout(saved_config_layout)

        # Separator
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setFrameShadow(QFrame.Shadow.Sunken)
        left_layout.addWidget(sep)

        # Project selection controls
        proj_title = QLabel("Projets")
        proj_title.setObjectName("section_subtitle")
        proj_title.setStyleSheet("font-weight: bold; font-size: 14px; margin-bottom: 4px;")
        left_layout.addWidget(proj_title)

        sel_layout = QGridLayout()
        sel_layout.setSpacing(8)

        self._select_all_btn = QPushButton("Tout sélectionner")
        self._select_all_btn.setObjectName("compact")
        self._select_all_btn.clicked.connect(self._select_all)
        sel_layout.addWidget(self._select_all_btn, 0, 0)

        self._clear_all_btn = QPushButton("Tout désélectionner")
        self._clear_all_btn.setObjectName("compact")
        self._clear_all_btn.clicked.connect(self._clear_all)
        sel_layout.addWidget(self._clear_all_btn, 0, 1)

        self._filter_by_tag_btn = QPushButton("Filtrer par étiquette")
        self._filter_by_tag_btn.setObjectName("compact")
        self._filter_by_tag_btn.clicked.connect(self._filter_by_tag)
        sel_layout.addWidget(self._filter_by_tag_btn, 1, 0)

        self._show_all_btn = QPushButton("Tout afficher")
        self._show_all_btn.setObjectName("compact")
        self._show_all_btn.clicked.connect(self.refresh)
        sel_layout.addWidget(self._show_all_btn, 1, 1)

        left_layout.addLayout(sel_layout)

        # Active tags display (selected filter tags shown as removable chips)
        self._active_tags_layout = QHBoxLayout()
        self._active_tags_layout.setSpacing(4)
        self._active_tags_layout.addStretch()
        left_layout.addLayout(self._active_tags_layout)
        self._active_tag_buttons: List[QPushButton] = []
        self._active_tags: List[str] = []

        # Project list (scrollable)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_widget = QWidget()
        self._project_layout = QVBoxLayout(scroll_widget)
        self._project_layout.setContentsMargins(8, 8, 8, 8)
        self._project_layout.setSpacing(6)
        scroll.setWidget(scroll_widget)
        left_layout.addWidget(scroll)

        # Separator
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.HLine)
        sep2.setFrameShadow(QFrame.Shadow.Sunken)
        left_layout.addWidget(sep2)

        # Generate button
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self._generate_btn = QPushButton("📄  Générer le CV")
        self._generate_btn.setObjectName("primary")
        self._generate_btn.clicked.connect(self._on_generate)
        btn_layout.addWidget(self._generate_btn)
        left_layout.addLayout(btn_layout)

        # Status label
        self._status_label = QLabel("")
        self._status_label.setObjectName("status")
        left_layout.addWidget(self._status_label)
        left_layout.addStretch()

        left_panel.setMinimumWidth(CONFIG_PANEL_MIN_WIDTH)
        left_panel.setMaximumWidth(CONFIG_PANEL_MAX_WIDTH)
        left_panel.setSizePolicy(QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)
        main_layout.addWidget(left_panel, 0)

        # --- Right panel: live preview ---
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        # Container for PDF preview
        self._preview_container = QWidget()
        container_layout = QVBoxLayout(self._preview_container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(0)

        # Label that holds the PDF-as-image, top-aligned
        self._preview_label = QLabel()
        self._preview_label.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        self._preview_label.setMinimumSize(400, 300)
        container_layout.addWidget(self._preview_label, 1)

        right_layout.addWidget(self._preview_container)

        right_panel.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        main_layout.addWidget(right_panel, 1)

        # Debounced preview update timer
        self._preview_timer = QTimer(self)
        self._preview_timer.setSingleShot(True)
        self._preview_timer.setInterval(PREVIEW_DEBOUNCE_MS)
        self._preview_timer.timeout.connect(self._update_preview)

        # Debounced resize timer — re-render preview when window is resized
        self._resize_timer = QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.setInterval(300)
        self._resize_timer.timeout.connect(self._update_preview)

    def showEvent(self, event) -> None:
        """Render the preview after the widget is shown and layout is settled."""
        super().showEvent(event)
        self._load_saved_configs()
        if self._first_show:
            self._first_show = False
            # Delay to let the layout manager finish distributing space after QStackedWidget switch
            QTimer.singleShot(300, self._update_preview)

    def resizeEvent(self, event) -> None:
        """Re-render the preview when the widget is resized."""
        super().resizeEvent(event)
        if not self._first_show:
            # Debounce resize events to avoid re-rendering too frequently
            self._resize_timer.start()

    def _schedule_preview_update(self) -> None:
        """Schedule a debounced preview update. Skip if widget hasn't been shown yet."""
        if self._first_show:
            return  # Wait for showEvent to render the first preview
        if self._preview_timer:
            self._preview_timer.start()

    def _update_preview(self) -> None:
        """Render the current configuration and show it in the preview panel."""
        selected = self._get_selected_projects()
        if not selected:
            self._show_preview_placeholder("Sélectionnez au moins un projet pour voir l'aperçu.")
            return

        personal = self._load_personal()
        if personal is None:
            self._show_preview_placeholder("Aucune information personnelle trouvée. Remplissez vos informations d'abord.")
            return

        template_name = self._template_combo.currentData()
        if not template_name:
            self._show_preview_placeholder("Aucun modèle sélectionné.")
            return

        try:
            if self._active_config is not None:
                personal, selected = self._filter_service.apply_content_filters(
                    personal, selected, self._active_config
                )
            html = self._template_service.render(template_name, personal, selected)
            self._display_preview(html)
        except Exception as e:
            self._show_preview_error(f"Erreur de rendu: {e}")

    def _display_preview(self, html: str) -> None:
        """Display HTML content in the preview panel as a rendered PDF image.

        Renders HTML → PDF via WeasyPrint (same as CLI), then converts the PDF
        pages to images via PyMuPDF and displays them in a QLabel.
        This gives an exact visual match to the exported PDF.
        """
        if self._preview_label is None:
            return
        try:
            from weasyprint import HTML as WeasyHTML
            import pymupdf

            # Step 1: Render HTML to PDF bytes (same engine as CLI)
            pdf_bytes = WeasyHTML(string=html).write_pdf()

            # Step 2: Render PDF pages to pixmaps via PNG bytes (most reliable)
            doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
            page_pixmaps = []
            for page_num in range(len(doc)):
                page = doc[page_num]
                mat = pymupdf.Matrix(2, 2)  # 2x for crisp display
                pixmap = page.get_pixmap(matrix=mat)
                png_bytes = pixmap.tobytes("png")
                # Load PNG bytes into QPixmap
                pm = QPixmap()
                pm.loadFromData(png_bytes, "PNG")
                page_pixmaps.append(pm)
            doc.close()

            if not page_pixmaps:
                self._show_preview_error("Aucune page dans le PDF.")
                return

            # Step 3: Combine pages vertically with spacing
            spacing = 40  # px between pages
            total_height = sum(p.height() for p in page_pixmaps) + spacing * (len(page_pixmaps) - 1)
            max_width = max(p.width() for p in page_pixmaps)

            # Create a combined pixmap with pages stacked vertically
            combined = QPixmap(max_width, total_height)
            combined.fill(Qt.GlobalColor.white)
            painter = QPainter(combined)
            y_offset = 0
            for pm in page_pixmaps:
                painter.drawPixmap(0, y_offset, pm)
                y_offset += pm.height() + spacing
            painter.end()

            # Step 4: Scale to fill the available preview area while maintaining aspect ratio
            container = self._preview_container
            avail_w = max(container.width(), 100)
            avail_h = max(container.height(), 100)

            # Scale to fit within both dimensions (keep aspect ratio)
            scale_w = avail_w / combined.width()
            scale_h = avail_h / combined.height()
            scale = min(scale_w, scale_h)

            scaled_w = int(combined.width() * scale)
            scaled_h = int(combined.height() * scale)
            scaled = combined.scaled(
                scaled_w, scaled_h,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )

            self._preview_label.setPixmap(scaled)
        except ImportError:
            # WeasyPrint or PyMuPDF not installed — show placeholder
            self._show_preview_placeholder("WeasyPrint ou PyMuPDF non installé.")
        except Exception as e:
            self._show_preview_error(f"Erreur de rendu: {e}")

    def _show_preview_placeholder(self, message: str) -> None:
        """Show a placeholder message in the preview panel."""
        if self._preview_label is None:
            return
        self._preview_label.setText(message)
        self._preview_label.setStyleSheet(
            "color: #888; font-size: 16px;"
        )
        self._preview_label.setAlignment(
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop
        )

    def _show_preview_error(self, message: str) -> None:
        """Show an error message in the preview panel."""
        if self._preview_label is None:
            return
        self._preview_label.setText(f"⚠️ {message}")
        self._preview_label.setStyleSheet(
            "color: #e74c3c; font-size: 16px;"
        )
        self._preview_label.setAlignment(
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop
        )

    def refresh(self) -> None:
        """Reload projects and rebuild checkbox list."""
        try:
            self._projects = self._project_service.list_projects()
        except Exception as e:
            QMessageBox.warning(self, "Erreur", f"Impossible de charger les projets: {e}")
            return
        self._build_project_list(self._projects)
        self._schedule_preview_update()

    def _build_project_list(self, projects: List[Project]) -> None:
        """Build the checkbox list for project selection."""
        self._displayed_projects = list(projects)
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
            cb.stateChanged.connect(self._schedule_preview_update)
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

    def _load_saved_configs(self) -> None:
        """Reload saved CV configurations into the selector."""
        selected_name = self._saved_config_combo.currentText()
        signals_blocked = self._saved_config_combo.blockSignals(True)
        self._saved_config_combo.clear()
        self._saved_config_combo.addItem("Sélectionner une configuration...", None)

        for config_path in sorted(list_yaml_files(CONFIGS_DIR_PATH)):
            try:
                config = CVConfig.from_dict(read_yaml(config_path))
            except Exception:
                continue
            self._saved_config_combo.addItem(config.name, config)

        selected_index = self._saved_config_combo.findText(selected_name)
        if selected_index > 0:
            self._saved_config_combo.setCurrentIndex(selected_index)
        self._saved_config_combo.blockSignals(signals_blocked)
        if selected_index > 0:
            self._on_saved_config_selected(selected_index)
        else:
            self._active_config = None

    def _select_all(self) -> None:
        """Select all projects."""
        for cb in self._checkboxes:
            cb.setChecked(True)
        self._schedule_preview_update()

    def _clear_all(self) -> None:
        """Deselect all projects."""
        for cb in self._checkboxes:
            cb.setChecked(False)
        self._schedule_preview_update()

    def _on_saved_config_selected(self, index: int) -> None:
        """Apply a saved configuration to the generation controls."""
        config = self._saved_config_combo.itemData(index)
        if not isinstance(config, CVConfig):
            self._active_config = None
            return
        self._active_config = config

        template_index = self._template_combo.findData(config.template)
        if template_index < 0:
            QMessageBox.warning(
                self,
                "Modèle introuvable",
                f"Le modèle '{config.template}' de cette configuration n'est pas disponible.",
            )
        else:
            self._template_combo.setCurrentIndex(template_index)

        self._active_tags = list(config.filter_tags)
        if config.filter_tags:
            projects = self._filter_service.filter_by_tags(self._projects, config.filter_tags)
        elif config.selected_projects:
            projects = self._filter_service.select_by_titles(self._projects, config.selected_projects)
        else:
            projects = list(self._projects)

        self._build_project_list(projects)
        self._build_active_tags()
        self._status_label.setText("")
        self._schedule_preview_update()

    def _filter_by_tag(self) -> None:
        """Show a dialog with all existing tags for selection, then filter projects."""
        all_tags = sorted(set(tag for p in self._projects for tag in p.tags))
        if not all_tags:
            QMessageBox.information(self, "Info", "Aucune étiquette disponible.")
            return

        # Build dialog with checkboxes for each tag
        dialog = QDialog(self)
        dialog.setWindowTitle("Filtrer par étiquettes")
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(8)

        info_label = QLabel("Sélectionnez les étiquettes pour filtrer les projets:")
        layout.addWidget(info_label)

        # Scrollable tag list
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setMaximumHeight(400)
        scroll_widget = QWidget()
        tag_layout = QVBoxLayout(scroll_widget)
        tag_layout.setContentsMargins(8, 8, 8, 8)
        tag_layout.setSpacing(4)

        tag_checkboxes: List[tuple[QCheckBox, str]] = []
        for tag in all_tags:
            # Count projects with this tag
            count = sum(1 for p in self._projects if tag in p.tags)
            cb = QCheckBox(f"{tag}  ({count})")
            # Pre-check if already active
            cb.setChecked(tag in self._active_tags)
            cb.stateChanged.connect(lambda _, t=tag: None)  # placeholder
            tag_layout.addWidget(cb)
            tag_checkboxes.append((cb, tag))

        # Select all / clear all buttons
        select_all_tags_btn = QPushButton("✓  Tout sélectionner")
        select_all_tags_btn.clicked.connect(lambda: [cb.setChecked(True) for cb, _ in tag_checkboxes])
        tag_layout.addWidget(select_all_tags_btn)

        clear_all_tags_btn = QPushButton("✗  Tout désélectionner")
        clear_all_tags_btn.clicked.connect(lambda: [cb.setChecked(False) for cb, _ in tag_checkboxes])
        tag_layout.addWidget(clear_all_tags_btn)

        tag_layout.addStretch()
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)

        # Buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        set_default_window_size(dialog, 560, 600, 480, 440)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            selected_tags = [tag for cb, tag in tag_checkboxes if cb.isChecked()]
            if selected_tags:
                self._active_tags = selected_tags
                self._apply_tag_filter()
            else:
                # No tags selected — clear filter
                self._active_tags = []
                self._build_active_tags()
                self.refresh()

    def _apply_tag_filter(self) -> None:
        """Apply the currently active tag filters to the project list."""
        if not self._active_tags:
            self.refresh()
            return
        filtered = self._filter_service.filter_by_tags(self._projects, self._active_tags)
        self._build_project_list(filtered)
        self._build_active_tags()
        self._schedule_preview_update()

    def _build_active_tags(self) -> None:
        """Build the active tag chip buttons."""
        # Clear existing
        for btn in self._active_tag_buttons:
            btn.deleteLater()
        self._active_tag_buttons = []

        # Remove old stretch
        while self._active_tags_layout.count() > 0:
            item = self._active_tags_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._active_tags_layout.addStretch()

        if not self._active_tags:
            return

        # Add a label
        label = QLabel("Filtres actifs:")
        label.setStyleSheet("font-size: 11px; color: #a6adc8; font-style: italic;")
        self._active_tags_layout.addWidget(label)

        for tag in self._active_tags:
            btn = QPushButton(f" {tag} ✕ ")
            btn.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            btn.setStyleSheet(
                "QPushButton { "
                "background-color: #89b4fa; color: #1e1e2e; border: none; "
                "border-radius: 4px; font-size: 10px; font-weight: bold; "
                "padding: 2px 8px; } "
                "QPushButton:hover { background-color: #74c7ec; }"
            )
            btn.setFont(QFont("Segoe UI", 10))
            btn.clicked.connect(lambda checked, t=tag: self._remove_active_tag(t))
            self._active_tags_layout.addWidget(btn)
            self._active_tag_buttons.append(btn)

    def _remove_active_tag(self, tag: str) -> None:
        """Remove a tag from the active filter list and re-apply."""
        self._active_tags = [t for t in self._active_tags if t != tag]
        if self._active_tags:
            self._apply_tag_filter()
        else:
            self._build_active_tags()
            self.refresh()

    def _get_selected_projects(self) -> List[Project]:
        """Get projects that are checked."""
        selected = []
        for i, cb in enumerate(self._checkboxes):
            if cb.isChecked() and i < len(self._displayed_projects):
                selected.append(self._displayed_projects[i])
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

        if self._active_config is not None:
            personal, selected = self._filter_service.apply_content_filters(
                personal, selected, self._active_config
            )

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






