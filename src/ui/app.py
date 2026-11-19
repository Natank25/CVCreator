from __future__ import annotations

import sys
from typing import Optional

from PyQt6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from src.cli.options import PROJECTS_FILE, TEMPLATES_DIR_PATH
from src.services.project_service import ProjectService
from src.ui.screens.projects import ProjectsScreen
from src.ui.screens.personal import PersonalScreen
from src.ui.screens.education import EducationScreen
from src.ui.screens.experience import ExperienceScreen
from src.ui.screens.generate import GenerateScreen
from src.ui.screens.configs import ConfigsScreen


class MainWindow(QMainWindow):
    """Main application window with sidebar navigation and stacked screens."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("CVCreator")
        self.setMinimumSize(900, 600)

        self._project_service = ProjectService(PROJECTS_FILE)

        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Sidebar
        self._sidebar = QWidget()
        self._sidebar.setFixedWidth(180)
        sidebar_layout = QVBoxLayout(self._sidebar)
        sidebar_layout.setContentsMargins(8, 8, 8, 8)
        sidebar_layout.setSpacing(4)

        # Title
        title_btn = QPushButton("📄 CVCreator")
        title_btn.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        title_btn.setFixedHeight(50)
        title_btn.setEnabled(False)
        sidebar_layout.addWidget(title_btn)

        # Navigation buttons
        self._nav_buttons: list[tuple[QPushButton, str]] = []
        screens_map: dict[str, QWidget] = {}

        # Projects
        projects_screen = ProjectsScreen(self._project_service)
        screens_map["projects"] = projects_screen
        btn = self._add_nav_btn("📁 Projets", sidebar_layout)
        btn.clicked.connect(lambda: self._switch_to("projects"))
        self._nav_buttons.append((btn, "projects"))

        # Personal
        personal_screen = PersonalScreen()
        screens_map["personal"] = personal_screen
        btn = self._add_nav_btn("👤 Personnel", sidebar_layout)
        btn.clicked.connect(lambda: self._switch_to("personal"))
        self._nav_buttons.append((btn, "personal"))

        # Education
        education_screen = EducationScreen()
        screens_map["education"] = education_screen
        btn = self._add_nav_btn("🎓 Formation", sidebar_layout)
        btn.clicked.connect(lambda: self._switch_to("education"))
        self._nav_buttons.append((btn, "education"))

        # Experience
        experience_screen = ExperienceScreen()
        screens_map["experience"] = experience_screen
        btn = self._add_nav_btn("💼 Expérience", sidebar_layout)
        btn.clicked.connect(lambda: self._switch_to("experience"))
        self._nav_buttons.append((btn, "experience"))

        # Generate
        generate_screen = GenerateScreen(self._project_service)
        screens_map["generate"] = generate_screen
        btn = self._add_nav_btn("📄 Générer CV", sidebar_layout)
        btn.clicked.connect(lambda: self._switch_to("generate"))
        self._nav_buttons.append((btn, "generate"))

        # Configs
        configs_screen = ConfigsScreen()
        screens_map["configs"] = configs_screen
        btn = self._add_nav_btn("⚙️ Configs", sidebar_layout)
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

    def _add_nav_btn(self, text: str, layout: QVBoxLayout) -> QPushButton:
        """Add a navigation button to the sidebar."""
        btn = QPushButton(text)
        btn.setFixedHeight(40)
        btn.setStyleSheet("""
            QPushButton {
                text-align: left;
                padding-left: 12px;
                background-color: transparent;
                border: none;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
        """)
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
            # Highlight active button
            for btn, name in self._nav_buttons:
                if name == screen_name:
                    btn.setStyleSheet("""
                        QPushButton {
                            text-align: left;
                            padding-left: 12px;
                            background-color: #d0d0d0;
                            border: none;
                            font-weight: bold;
                        }
                        QPushButton:hover {
                            background-color: #c0c0c0;
                        }
                    """)
                else:
                    btn.setStyleSheet("""
                        QPushButton {
                            text-align: left;
                            padding-left: 12px;
                            background-color: transparent;
                            border: none;
                        }
                        QPushButton:hover {
                            background-color: #e0e0e0;
                        }
                    """)

    def refresh_all(self) -> None:
        """Refresh all screens."""
        for screen in self._screens.values():
            if hasattr(screen, "refresh"):
                screen.refresh()


def run() -> int:
    """Launch the PyQt6 GUI application."""
    app = QApplication(sys.argv)
    app.setStyle("Fusion")  # Consistent cross-platform style
    window = MainWindow()
    window.show()
    return app.exec()
