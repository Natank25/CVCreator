from __future__ import annotations

from dataclasses import replace
from typing import List

from PyQt6.QtCore import Qt, QThread, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from src.models.config import CVConfig
from src.models.personal import PersonalInfo
from src.models.project import Project
from src.paths import CONFIGS_DIR_PATH, PERSONAL_FILE, TEMPLATES_DIR_PATH
from src.services.config_service import ConfigService
from src.services.cv_builder import CVBuilder
from src.services.export_service import ExportService
from src.services.filter_service import FilterService
from src.services.personal_service import PersonalService
from src.services.project_service import ProjectService
from src.services.template_service import TemplateService
from src.ui.widgets.form_style import style_form_labels
from src.ui.widgets.window_sizing import set_default_window_size

# Debounce interval (ms)
PREVIEW_DEBOUNCE_MS = 300
# Left config panel width constraints
CONFIG_PANEL_MIN_WIDTH = 320
CONFIG_PANEL_MAX_WIDTH = 360
# Preview layout: padding around the pages, gap between pages, widest page display
PREVIEW_MARGIN = 24
PREVIEW_PAGE_SPACING = 24
PREVIEW_MAX_PAGE_WIDTH = 900
PREVIEW_BACKGROUND = "#11111b"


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


class PreviewWorker(QThread):
    """Background worker that renders the preview pages (HTML → PDF → PNG)."""

    rendered = pyqtSignal(int, list)  # request id, list of PNG bytes per page
    failed = pyqtSignal(int, str)     # request id, error message

    def __init__(self, export_service: ExportService, request_id: int, html_content: str):
        super().__init__()
        self._export_service = export_service
        self._request_id = request_id
        self._html_content = html_content

    def run(self) -> None:
        try:
            pages = self._export_service.render_preview_pages(self._html_content)
            self.rendered.emit(self._request_id, pages)
        except ImportError:
            self.failed.emit(self._request_id, "WeasyPrint ou PyMuPDF non installé.")
        except Exception as e:
            self.failed.emit(self._request_id, f"Erreur de rendu: {e}")


class GenerateScreen(QWidget):
    """Screen for CV generation with project selection, template choice, live preview, and export."""

    def __init__(self, project_service: ProjectService, parent=None):
        super().__init__(parent)
        self._project_service = project_service
        self._filter_service = FilterService()
        self._cv_builder = CVBuilder(self._filter_service)
        self._template_service = TemplateService(TEMPLATES_DIR_PATH)
        self._export_service = ExportService(base_url=TEMPLATES_DIR_PATH)
        self._projects: List[Project] = []
        self._displayed_projects: List[Project] = []
        self._checkboxes: List[QCheckBox] = []
        self._active_config: CVConfig | None = None
        self._worker: ExportWorker | None = None
        self._preview_timer: QTimer | None = None
        self._preview_request_id = 0
        self._preview_workers: set[PreviewWorker] = set()
        self._preview_pixmap: QPixmap | None = None
        self._first_show = True
        self._setup_ui()
        self._load_saved_configs()
        self.refresh()  # Loads projects and checkboxes, but preview waits for showEvent
        app = QApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(self.wait_for_workers)

    def wait_for_workers(self) -> None:
        """Block until background preview/export threads finish (used on quit)."""
        for worker in list(self._preview_workers):
            worker.wait()
        if self._worker is not None:
            self._worker.wait()

    def _setup_ui(self) -> None:
        """Set up the screen UI: configuration card on the left, live preview on the right."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Générer un CV")
        title.setObjectName("section_title")
        layout.addWidget(title)

        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(16)
        layout.addLayout(main_layout, 1)

        # --- Left panel: configuration card ---
        left_panel = QFrame()
        left_panel.setObjectName("card")
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(16, 16, 16, 16)
        left_layout.setSpacing(12)

        left_layout.addWidget(self._card_title("CONFIGURATION"))

        options_layout = QFormLayout()
        options_layout.setHorizontalSpacing(12)
        options_layout.setVerticalSpacing(8)
        options_layout.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        options_layout.setLabelAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        self._template_label = QLabel("Modèle")
        self._template_combo = QComboBox()
        self._load_templates()
        self._template_combo.currentIndexChanged.connect(self._schedule_preview_update)
        options_layout.addRow(self._template_label, self._template_combo)

        self._format_label = QLabel("Format")
        self._format_combo = QComboBox()
        self._format_combo.addItem("PDF", "pdf")
        self._format_combo.addItem("Markdown", "markdown")
        self._format_combo.currentIndexChanged.connect(self._schedule_preview_update)
        options_layout.addRow(self._format_label, self._format_combo)

        self._saved_config_combo = QComboBox()
        self._saved_config_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self._saved_config_combo.setMinimumContentsLength(12)
        self._saved_config_combo.currentIndexChanged.connect(self._on_saved_config_selected)
        options_layout.addRow(QLabel("Config."), self._saved_config_combo)
        style_form_labels(options_layout, self._template_combo)
        left_layout.addLayout(options_layout)

        left_layout.addWidget(self._card_separator())

        # Project selection controls
        proj_header = QHBoxLayout()
        proj_header.addWidget(self._card_title("PROJETS"))
        proj_header.addStretch()
        self._project_count_label = QLabel("")
        self._project_count_label.setObjectName("section_hint")
        proj_header.addWidget(self._project_count_label)
        left_layout.addLayout(proj_header)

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
        self._project_layout.setContentsMargins(0, 4, 0, 4)
        self._project_layout.setSpacing(2)
        self._project_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(scroll_widget)
        left_layout.addWidget(scroll, 1)

        left_layout.addWidget(self._card_separator())

        # Generate button
        self._generate_btn = QPushButton("Générer le CV")
        self._generate_btn.setObjectName("primary")
        self._generate_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._generate_btn.clicked.connect(self._on_generate)
        left_layout.addWidget(self._generate_btn)

        # Status label
        self._status_label = QLabel("")
        self._status_label.setObjectName("status")
        self._status_label.setWordWrap(True)
        left_layout.addWidget(self._status_label)

        left_panel.setMinimumWidth(CONFIG_PANEL_MIN_WIDTH)
        left_panel.setMaximumWidth(CONFIG_PANEL_MAX_WIDTH)
        left_panel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        main_layout.addWidget(left_panel, 0)

        # --- Right panel: live preview (scrollable, pages fit to width) ---
        self._preview_scroll = QScrollArea()
        self._preview_scroll.setObjectName("preview_scroll")
        self._preview_scroll.setWidgetResizable(True)
        self._preview_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._preview_container = QWidget()
        container_layout = QVBoxLayout(self._preview_container)
        container_layout.setContentsMargins(PREVIEW_MARGIN, PREVIEW_MARGIN, PREVIEW_MARGIN, PREVIEW_MARGIN)
        container_layout.setSpacing(0)

        self._preview_label = QLabel()
        self._preview_label.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        self._preview_label.setWordWrap(True)
        container_layout.addWidget(self._preview_label, 1)

        self._preview_scroll.setWidget(self._preview_container)
        self._preview_scroll.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        main_layout.addWidget(self._preview_scroll, 1)

        # Debounced preview update timer
        self._preview_timer = QTimer(self)
        self._preview_timer.setSingleShot(True)
        self._preview_timer.setInterval(PREVIEW_DEBOUNCE_MS)
        self._preview_timer.timeout.connect(self._update_preview)

        # Debounced resize timer — rescale the cached preview when window is resized
        self._resize_timer = QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.setInterval(150)
        self._resize_timer.timeout.connect(self._rescale_preview)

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

        try:
            personal = self._load_personal()
        except Exception as e:
            self._show_preview_error(f"Impossible de lire les informations personnelles: {e}")
            return
        if personal is None:
            self._show_preview_placeholder("Aucune information personnelle trouvée. Remplissez vos informations d'abord.")
            return

        template_name = self._template_combo.currentData()
        if not template_name:
            self._show_preview_placeholder("Aucun modèle sélectionné.")
            return

        try:
            if self._active_config is not None:
                personal, selected = self._cv_builder.apply_content(
                    personal, selected, self._active_config
                )
            html = self._template_service.render(template_name, personal, selected)
        except Exception as e:
            self._show_preview_error(f"Erreur de rendu: {e}")
            return
        self._display_preview(html)

    def _display_preview(self, html: str) -> None:
        """Render HTML in a background thread and show it as page images.

        Renders HTML → PDF via WeasyPrint (same engine as export), then
        rasterizes the pages with PyMuPDF, so the preview matches the PDF.
        Only the most recent request is displayed; stale results are dropped.
        """
        if self._preview_label is None:
            return
        self._preview_request_id += 1
        worker = PreviewWorker(self._export_service, self._preview_request_id, html)
        worker.rendered.connect(self._on_preview_rendered)
        worker.failed.connect(self._on_preview_failed)
        worker.finished.connect(lambda w=worker: self._preview_workers.discard(w))
        self._preview_workers.add(worker)
        worker.start()

    def _on_preview_failed(self, request_id: int, message: str) -> None:
        if request_id == self._preview_request_id:
            self._preview_pixmap = None
            self._show_preview_error(message)

    def _on_preview_rendered(self, request_id: int, pages: list) -> None:
        """Combine rendered pages into one pixmap and display it."""
        if request_id != self._preview_request_id:
            return  # A newer render is pending
        page_pixmaps = []
        for png_bytes in pages:
            pm = QPixmap()
            pm.loadFromData(png_bytes, "PNG")
            page_pixmaps.append(pm)
        if not page_pixmaps:
            self._preview_pixmap = None
            self._show_preview_error("Aucune page dans le PDF.")
            return

        spacing = PREVIEW_PAGE_SPACING
        total_height = sum(p.height() for p in page_pixmaps) + spacing * (len(page_pixmaps) - 1)
        max_width = max(p.width() for p in page_pixmaps)
        combined = QPixmap(max_width, total_height)
        combined.fill(QColor(PREVIEW_BACKGROUND))
        painter = QPainter(combined)
        y_offset = 0
        for pm in page_pixmaps:
            painter.drawPixmap(0, y_offset, pm)
            y_offset += pm.height() + spacing
        painter.end()

        self._preview_pixmap = combined
        self._preview_label.setObjectName("")
        self._preview_label.setStyleSheet("background-color: transparent;")
        self._rescale_preview()

    def _rescale_preview(self) -> None:
        """Fit the cached preview pages to the preview width; taller content scrolls."""
        if self._preview_label is None or self._preview_pixmap is None:
            return
        viewport_w = self._preview_scroll.viewport().width()
        scrollbar_w = self._preview_scroll.verticalScrollBar().sizeHint().width()
        avail_w = viewport_w - 2 * PREVIEW_MARGIN - scrollbar_w
        target_w = max(200, min(avail_w, PREVIEW_MAX_PAGE_WIDTH, self._preview_pixmap.width()))
        scaled = self._preview_pixmap.scaledToWidth(
            target_w, Qt.TransformationMode.SmoothTransformation
        )
        self._preview_label.setPixmap(scaled)

    def _show_preview_placeholder(self, message: str) -> None:
        """Show a placeholder message in the preview panel."""
        if self._preview_label is None:
            return
        self._preview_request_id += 1  # Discard any render still in flight
        self._preview_pixmap = None
        self._show_preview_text(message, "preview_message")

    def _show_preview_error(self, message: str) -> None:
        """Show an error message in the preview panel."""
        if self._preview_label is None:
            return
        self._preview_pixmap = None
        self._show_preview_text(f"⚠️ {message}", "preview_error")

    def _show_preview_text(self, message: str, object_name: str) -> None:
        """Replace the preview pages with a themed message."""
        self._preview_label.clear()
        self._preview_label.setText(message)
        self._preview_label.setStyleSheet("")
        self._preview_label.setObjectName(object_name)
        self._preview_label.style().unpolish(self._preview_label)
        self._preview_label.style().polish(self._preview_label)

    @staticmethod
    def _card_title(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("card_title")
        return label

    @staticmethod
    def _card_separator() -> QFrame:
        separator = QFrame()
        separator.setObjectName("card_separator")
        separator.setFrameShape(QFrame.Shape.NoFrame)
        return separator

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
            label.setWordWrap(True)
            self._project_layout.addWidget(label)
            self._update_project_count()
            return

        for project in projects:
            cb = QCheckBox(project.title)
            cb.setChecked(True)  # Default: all selected
            cb.stateChanged.connect(self._schedule_preview_update)
            cb.stateChanged.connect(self._update_project_count)
            self._project_layout.addWidget(cb)
            self._checkboxes.append(cb)
        self._update_project_count()

    def _update_project_count(self) -> None:
        """Show how many of the displayed projects are selected."""
        selected = sum(cb.isChecked() for cb in self._checkboxes)
        self._project_count_label.setText(f"{selected} / {len(self._checkboxes)} sélectionnés")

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

        config_service = ConfigService(CONFIGS_DIR_PATH)
        for config in config_service.list_configs():
            self._saved_config_combo.addItem(config.name, config)
        if config_service.load_errors:
            names = ", ".join(name for name, _ in config_service.load_errors)
            self._saved_config_combo.setToolTip(f"Configurations illisibles ignorées: {names}")
        else:
            self._saved_config_combo.setToolTip("")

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
        try:
            projects = self._cv_builder.select_projects(self._projects, config)
        except ValueError as e:
            QMessageBox.warning(self, "Période invalide", str(e))
            projects = self._cv_builder.select_projects(
                self._projects, replace(config, date_range=None)
            )

        self._build_project_list(projects)
        self._build_active_tags()
        missing = self._cv_builder.missing_projects(self._projects, config)
        self._status_label.setText(
            f"Projets introuvables: {', '.join(missing)}" if missing else ""
        )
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
        """Load personal info; None if the file is missing or empty.

        Parse and schema errors are raised so they can be shown to the user.
        """
        return PersonalService(PERSONAL_FILE).load_optional()

    def _on_generate(self) -> None:
        """Generate and export the CV."""
        selected = self._get_selected_projects()
        if not selected:
            QMessageBox.warning(self, "Erreur", "Sélectionnez au moins un projet.")
            return

        try:
            personal = self._load_personal()
        except Exception as e:
            QMessageBox.warning(self, "Erreur", f"Impossible de lire les informations personnelles: {e}")
            return
        if personal is None:
            QMessageBox.warning(self, "Erreur", "Aucune information personnelle trouvée. Remplissez vos informations d'abord.")
            return

        template_name = self._template_combo.currentData()
        if not template_name:
            QMessageBox.warning(self, "Erreur", "Aucun modèle sélectionné.")
            return
        fmt = self._format_combo.currentData()

        if self._active_config is not None:
            personal, selected = self._cv_builder.apply_content(
                personal, selected, self._active_config
            )

        # Ask for output path
        extension = "pdf" if fmt == "pdf" else "md"
        filter_text = "PDF (*.pdf)" if fmt == "pdf" else "Markdown (*.md)"
        default_name = f"cv.{extension}"
        output_path, _ = QFileDialog.getSaveFileName(
            self,
            "Enregistrer le CV",
            default_name,
            filter_text,
        )
        if not output_path:
            return
        if not output_path.lower().endswith(f".{extension}"):
            output_path += f".{extension}"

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






