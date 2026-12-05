from __future__ import annotations

import sys

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from src.paths import PROJECTS_FILE
from src.services.project_service import ProjectService
from src.ui.screens.configs import ConfigsScreen
from src.ui.screens.education import EducationScreen
from src.ui.screens.experience import ExperienceScreen
from src.ui.screens.generate import GenerateScreen
from src.ui.screens.personal import PersonalScreen
from src.ui.screens.projects import ProjectsScreen
from src.ui.theme import DARK_THEME
from src.ui.widgets.window_sizing import set_default_window_size


class MainWindow(QMainWindow):
    """Main application window with sidebar navigation and stacked screens."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("CVCreator")

        self._project_service = ProjectService(PROJECTS_FILE)

        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Sidebar
        self._sidebar = QWidget()
        self._sidebar.setObjectName("sidebar")
        self._sidebar.setFixedWidth(210)
        sidebar_layout = QVBoxLayout(self._sidebar)
        sidebar_layout.setContentsMargins(12, 20, 12, 16)
        sidebar_layout.setSpacing(2)

        # Title
        title = QLabel("CVCreator")
        title.setObjectName("sidebar_title")
        sidebar_layout.addWidget(title)
        subtitle = QLabel("Gestion et génération de CV")
        subtitle.setObjectName("sidebar_subtitle")
        sidebar_layout.addWidget(subtitle)
        sidebar_layout.addSpacing(12)
        sidebar_layout.addWidget(self._section_label("DONNÉES"))

        # Navigation buttons
        self._nav_buttons: list[tuple[QPushButton, str]] = []
        screens_map: dict[str, QWidget] = {}

        # Projects
        projects_screen = ProjectsScreen(self._project_service)
        screens_map["projects"] = projects_screen
        btn = self._add_nav_btn("📁  Projets", sidebar_layout)
        btn.clicked.connect(lambda: self._switch_to("projects"))
        self._nav_buttons.append((btn, "projects"))

        # Personal
        personal_screen = PersonalScreen()
        screens_map["personal"] = personal_screen
        btn = self._add_nav_btn("👤  Personnel", sidebar_layout)
        btn.clicked.connect(lambda: self._switch_to("personal"))
        self._nav_buttons.append((btn, "personal"))

        # Education
        education_screen = EducationScreen()
        screens_map["education"] = education_screen
        btn = self._add_nav_btn("🎓  Formation", sidebar_layout)
        btn.clicked.connect(lambda: self._switch_to("education"))
        self._nav_buttons.append((btn, "education"))

        # Experience
        experience_screen = ExperienceScreen()
        screens_map["experience"] = experience_screen
        btn = self._add_nav_btn("💼  Expérience", sidebar_layout)
        btn.clicked.connect(lambda: self._switch_to("experience"))
        self._nav_buttons.append((btn, "experience"))

        sidebar_layout.addSpacing(8)
        sidebar_layout.addWidget(self._section_label("CV"))

        # Generate
        generate_screen = GenerateScreen(self._project_service)
        screens_map["generate"] = generate_screen
        btn = self._add_nav_btn("📝  Générer CV", sidebar_layout)
        btn.clicked.connect(lambda: self._switch_to("generate"))
        self._nav_buttons.append((btn, "generate"))

        # Configs
        configs_screen = ConfigsScreen()
        screens_map["configs"] = configs_screen
        btn = self._add_nav_btn("⚙️  Configs", sidebar_layout)
        btn.clicked.connect(lambda: self._switch_to("configs"))
        self._nav_buttons.append((btn, "configs"))

        sidebar_layout.addStretch()

        main_layout.addWidget(self._sidebar)

        # Stacked widget for screens
        self._stack = QStackedWidget()
        for screen in screens_map.values():
            self._stack.addWidget(screen)
        main_layout.addWidget(self._stack)

        # Store references for refresh
        self._screens = screens_map

        # Default screen
        self._switch_to("projects")
        set_default_window_size(self, 1440, 900, 1100, 700)

    @staticmethod
    def _section_label(text: str) -> QLabel:
        """Create a small uppercase heading for a group of sidebar entries."""
        label = QLabel(text)
        label.setObjectName("sidebar_section")
        return label

    def _add_nav_btn(self, text: str, layout: QVBoxLayout) -> QPushButton:
        """Add a navigation button to the sidebar."""
        btn = QPushButton(text)
        btn.setCheckable(True)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFixedHeight(38)
        layout.addWidget(btn)
        return btn

    def _switch_to(self, screen_name: str) -> None:
        """Switch to a screen by name."""
        idx = -1
        for i, (_, name) in enumerate(self._nav_buttons):
            if name == screen_name:
                idx = i
                break

        if idx >= 0:
            self._stack.setCurrentIndex(idx)
            # Use checked state for active button highlighting (via stylesheet)
            for btn, name in self._nav_buttons:
                btn.setChecked(name == screen_name)

    def refresh_all(self) -> None:
        """Refresh all screens."""
        for screen in self._screens.values():
            if hasattr(screen, "refresh"):
                screen.refresh()


def run() -> int:
    """Launch the PyQt6 GUI application."""
    app = QApplication(sys.argv)
    app.setStyle("Fusion")  # Consistent cross-platform style
    app.setStyleSheet(DARK_THEME)
    window = MainWindow()
    window.show()
    return app.exec()
