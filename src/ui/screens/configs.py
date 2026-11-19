from __future__ import annotations

import os
from typing import List

from PyQt6.QtWidgets import (
    QHBoxLayout,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
    QMessageBox,
    QDialog,
    QInputDialog,
)

from src.models.config import CVConfig
from src.utils.file_io import read_yaml, write_yaml
from src.cli.options import CONFIGS_DIR_PATH


class ConfigsScreen(QWidget):
    """Screen for managing saved CV configurations."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._configs: List[CVConfig] = []
        self._setup_ui()
        self.refresh()

    def _setup_ui(self) -> None:
        """Set up the screen UI."""
        layout = QVBoxLayout(self)

        toolbar = QHBoxLayout()
        self._create_btn = QPushButton("➕ Créer")
        self._create_btn.clicked.connect(self._on_create)
        toolbar.addWidget(self._create_btn)

        self._load_btn = QPushButton("📂 Charger")
        self._load_btn.clicked.connect(self._on_load)
        toolbar.addWidget(self._load_btn)

        self._delete_btn = QPushButton("🗑️ Supprimer")
        self._delete_btn.clicked.connect(self._on_delete)
        toolbar.addWidget(self._delete_btn)

        self._refresh_btn = QPushButton("🔄 Actualiser")
        self._refresh_btn.clicked.connect(self.refresh)
        toolbar.addWidget(self._refresh_btn)

        layout.addLayout(toolbar)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self._config_list: QVBoxLayout = QVBoxLayout()
        self._config_list.setContentsMargins(0, 0, 0, 0)
        scroll_widget = QWidget()
        scroll_widget.setLayout(self._config_list)
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)

    def refresh(self) -> None:
        """Reload configs from the configs directory."""
        self._configs = []
        try:
            if os.path.isdir(CONFIGS_DIR_PATH):
                for filename in os.listdir(CONFIGS_DIR_PATH):
                    if filename.endswith(".yaml") or filename.endswith(".yml"):
                        filepath = os.path.join(CONFIGS_DIR_PATH, filename)
                        try:
                            data = read_yaml(filepath)
                            if data:
                                config = CVConfig.from_dict(data)
                                self._configs.append(config)
                        except Exception:
                            pass
        except Exception as e:
            QMessageBox.warning(self, "Erreur", f"Impossible de charger les configurations: {e}")
            return
        self._update_list()

    def _update_list(self) -> None:
        """Update the config list display."""
        for i in reversed(range(self._config_list.count())):
            widget = self._config_list.itemAt(i).widget()
            if widget is not None:
                widget.deleteLater()

        if not self._configs:
            from PyQt6.QtWidgets import QLabel
            label = QLabel("Aucune configuration sauvegardée.")
            self._config_list.addWidget(label)
            return

        for config in self._configs:
            btn = QPushButton(f"📋 {config.name}")
            btn.setToolTip(f"Modèle: {config.template}, Projets: {len(config.selected_projects)}, Étiquettes: {len(config.filter_tags)}")
            btn.setProperty("config_name", config.name)
            btn.clicked.connect(self._on_load)
            self._config_list.addWidget(btn)

    def _on_create(self) -> None:
        """Create a new config."""
        name, ok = QInputDialog.getText(self, "Nouvelle configuration", "Nom de la configuration:")
        if not ok or not name.strip():
            return

        template, ok = QInputDialog.getText(self, "Modèle", "Modèle de CV (minimal/detailed):", text="minimal")
        if not ok:
            return

        tags, ok = QInputDialog.getText(self, "Étiquettes", "Étiquettes (séparées par des virgules):")
        if not ok:
            return

        projects, ok = QInputDialog.getText(self, "Projets", "Projets sélectionnés (séparés par des virgules):")
        if not ok:
            return

        filter_tags = [t.strip().lower() for t in tags.split(",") if t.strip()] if tags.strip() else []
        selected_projects = [p.strip() for p in projects.split(",") if p.strip()] if projects.strip() else []

        config = CVConfig(
            name=name.strip(),
            template=template.strip() or "minimal",
            filter_tags=filter_tags,
            selected_projects=selected_projects,
        )

        filepath = os.path.join(CONFIGS_DIR_PATH, f"{config.name}.yaml")
        write_yaml(filepath, config.to_dict())
        QMessageBox.information(self, "Succès", f"Configuration '{config.name}' créée.")
        self.refresh()

    def _on_load(self) -> None:
        """Load the selected config (emit signal for the main window)."""
        sender = self.sender()
        if sender is None:
            return
        config_name = sender.property("config_name")
        if not config_name:
            return

        config = None
        for c in self._configs:
            if c.name == config_name:
                config = c
                break

        if config:
            QMessageBox.information(
                self,
                "Configuration chargée",
                f"Nom: {config.name}\nModèle: {config.template}\nÉtiquettes: {', '.join(config.filter_tags)}\nProjets: {', '.join(config.selected_projects)}",
            )

    def _on_delete(self) -> None:
        """Delete the selected config."""
        sender = self.sender()
        if sender is None:
            return
        config_name = sender.property("config_name")
        if not config_name:
            return

        reply = QMessageBox.question(
            self,
            "Confirmer",
            f"Supprimer la configuration '{config_name}' ?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            filepath = os.path.join(CONFIGS_DIR_PATH, f"{config_name}.yaml")
            if os.path.exists(filepath):
                os.remove(filepath)
            # Also try .yml
            filepath_yml = os.path.join(CONFIGS_DIR_PATH, f"{config_name}.yml")
            if os.path.exists(filepath_yml):
                os.remove(filepath_yml)
            QMessageBox.information(self, "Succès", f"Configuration '{config_name}' supprimée.")
            self.refresh()

    def get_configs(self) -> List[CVConfig]:
        """Return the current list of configs."""
        return list(self._configs)
