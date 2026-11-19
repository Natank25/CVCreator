from __future__ import annotations

import os
from typing import List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.models.config import CVConfig
from src.ui.widgets.entity_table import (
    ColumnDef,
    DialogConfig,
    EntityDescriptor,
    EntityTableScreen,
    YamlDirStorage,
)
from src.cli.options import CONFIGS_DIR_PATH


class ConfigEditDialog(QDialog):
    """Dialog for editing a CV configuration."""

    def __init__(self, config: CVConfig, parent=None):
        super().__init__(parent)
        self._config = config
        self._result: Optional[CVConfig] = None
        self._setup_ui()
        self._fill_form()

    def _setup_ui(self) -> None:
        """Set up the dialog UI."""
        self.setWindowTitle(f"Modifier: {self._config.name}")
        self.setMinimumSize(480, 400)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_widget = QWidget()
        form_layout = QFormLayout(scroll_widget)
        form_layout.setSpacing(12)

        # Name
        self._name_input = QLineEdit()
        self._name_input.setPlaceholderText("Nom de la configuration")
        form_layout.addRow("Nom *:", self._name_input)

        # Template
        self._template_input = QLineEdit()
        self._template_input.setPlaceholderText("minimal / detailed")
        form_layout.addRow("Modèle:", self._template_input)

        # Tags
        self._tags_input = QLineEdit()
        self._tags_input.setPlaceholderText("Étiquettes (séparées par des virgules)")
        form_layout.addRow("Étiquettes:", self._tags_input)

        # Projects
        self._projects_input = QLineEdit()
        self._projects_input.setPlaceholderText("Projets (séparés par des virgules)")
        form_layout.addRow("Projets:", self._projects_input)

        # Date range
        date_layout = QHBoxLayout()
        date_layout.setSpacing(12)
        self._date_start_input = QLineEdit()
        self._date_start_input.setPlaceholderText("JJ-MM-AAAA (optionnel)")
        self._date_end_input = QLineEdit()
        self._date_end_input.setPlaceholderText("JJ-MM-AAAA (optionnel)")
        date_layout.addWidget(QLabel("Début:"))
        date_layout.addWidget(self._date_start_input, 1)
        date_layout.addWidget(QLabel("Fin:"))
        date_layout.addWidget(self._date_end_input, 1)
        form_layout.addRow("Période:", date_layout)

        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)

        # Buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _fill_form(self) -> None:
        """Fill form fields with existing config data."""
        self._name_input.setText(self._config.name)
        self._template_input.setText(self._config.template)
        self._tags_input.setText(", ".join(self._config.filter_tags))
        self._projects_input.setText(", ".join(self._config.selected_projects))
        if self._config.date_range:
            self._date_start_input.setText(self._config.date_range.get("start", ""))
            self._date_end_input.setText(self._config.date_range.get("end", ""))

    def _on_accept(self) -> None:
        """Validate and accept the dialog."""
        name = self._name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Erreur", "Le nom est obligatoire.")
            return

        template = self._template_input.text().strip() or "minimal"
        tags_text = self._tags_input.text().strip()
        projects_text = self._projects_input.text().strip()

        filter_tags = [t.strip().lower() for t in tags_text.split(",") if t.strip()] if tags_text else []
        selected_projects = [p.strip() for p in projects_text.split(",") if p.strip()] if projects_text else []

        start_date = self._date_start_input.text().strip()
        end_date = self._date_end_input.text().strip()

        date_range = None
        if start_date or end_date:
            date_range = {}
            if start_date:
                date_range["start"] = start_date
            if end_date:
                date_range["end"] = end_date

        self._result = CVConfig(
            name=name,
            template=template,
            filter_tags=filter_tags,
            selected_projects=selected_projects,
            date_range=date_range,
        )
        self.accept()

    def get_config(self) -> Optional[CVConfig]:
        """Return the edited config if accepted."""
        return self._result


_configs_storage = YamlDirStorage(
    directory=CONFIGS_DIR_PATH,
    name_attr="name",
    from_dict=CVConfig.from_dict,
)

_BaseConfigsScreen = EntityTableScreen(EntityDescriptor(
    title="Configurations Sauvegardées",
    columns=[
        ColumnDef(
            "Nom", width=160, color="#cdd6f4",
            value=lambda e: e.name,
            has_value=lambda e: bool(e.name),
        ),
        ColumnDef(
            "Modèle", width=100, color="#89b4fa",
            value=lambda e: e.template,
            has_value=lambda e: bool(e.template),
        ),
        ColumnDef(
            "Étiquettes", width=180, color="#a6e3a1",
            value=lambda e: ", ".join(e.filter_tags) if e.filter_tags else "—",
            has_value=lambda e: bool(e.filter_tags),
        ),
        ColumnDef(
            "Projets", width=220, color="#f9e2af",
            value=lambda e: ", ".join(e.selected_projects) if e.selected_projects else "—",
            has_value=lambda e: bool(e.selected_projects),
        ),
        ColumnDef(
            "Période", width=160, color="#cba6f7",
            value=lambda e: (
                f"{e.date_range.get('start', '?')} → {e.date_range.get('end', '?')}"
                if e.date_range else "—"
            ),
            has_value=lambda e: bool(e.date_range),
        ),
    ],
    storage=_configs_storage,
    dialog=DialogConfig(
        dialog_class=ConfigEditDialog,
        entity_key="config",
        getter="get_config",
    ),
    delete_message=lambda e: f"Supprimer la configuration '{e.name}' ?",
    table_object_name="configs_table",
))


class ConfigsScreen(_BaseConfigsScreen):
    """Screen for managing saved CV configurations with custom CRUD."""

    def _setup_ui(self) -> None:
        """Override setup to add status bar and custom toolbar."""
        desc = self._descriptor
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel(desc.title)
        title.setObjectName("section_title")
        layout.addWidget(title)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)

        self._add_btn = QPushButton("➕  Créer")
        self._add_btn.setObjectName("primary")
        self._add_btn.clicked.connect(self._on_create)
        toolbar.addWidget(self._add_btn)

        self._edit_btn = QPushButton("✏️  Modifier")
        self._edit_btn.setObjectName("secondary")
        self._edit_btn.clicked.connect(self._on_edit)
        toolbar.addWidget(self._edit_btn)

        self._delete_btn = QPushButton("🗑️  Supprimer")
        self._delete_btn.setObjectName("danger")
        self._delete_btn.clicked.connect(self._on_delete)
        toolbar.addWidget(self._delete_btn)

        toolbar.addStretch()

        self._refresh_btn = QPushButton("🔄  Actualiser")
        self._refresh_btn.clicked.connect(self.refresh)
        toolbar.addWidget(self._refresh_btn)

        layout.addLayout(toolbar)

        columns = desc.columns
        self._table = QTableWidget()
        if desc.table_object_name:
            self._table.setObjectName(desc.table_object_name)
        self._table.setColumnCount(len(columns))
        self._table.setHorizontalHeaderLabels([col.header for col in columns])
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self._table.setAlternatingRowColors(True)
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.verticalHeader().setVisible(False)
        self._table.setShowGrid(False)
        self._table.itemSelectionChanged.connect(self._on_selection_changed_compat)
        layout.addWidget(self._table)

        self._status_label = QLabel("Sélectionnez une configuration pour voir les détails.")
        self._status_label.setObjectName("configs_status")
        layout.addWidget(self._status_label)

        self._update_action_buttons()

    def _on_selection_changed_compat(self) -> None:
        """Update status bar when selection changes."""
        self._update_action_buttons()
        selected = self._get_selected()
        if selected:
            _, config = selected
            tags_str = ", ".join(config.filter_tags) if config.filter_tags else "—"
            projects_str = ", ".join(config.selected_projects) if config.selected_projects else "—"
            self._status_label.setText(
                f"{config.name}  |  Modèle: {config.template}  |  Étiquettes: {tags_str}  |  Projets: {projects_str}"
            )
        else:
            self._status_label.setText("Sélectionnez une configuration pour voir les détails.")

    def _update_table(self) -> None:
        """Override to update status bar when empty."""
        assert self._table is not None
        columns = self._descriptor.columns
        self._table.setRowCount(len(self._items))

        if not self._items:
            self._status_label.setText("Aucune configuration sauvegardée.")
            self._update_action_buttons()
            return

        for i, config in enumerate(self._items):
            for col_idx, col_def in enumerate(columns):
                value = "—"
                has_val = False
                if col_def.value is not None:
                    value = col_def.value(config)
                if col_def.has_value is not None:
                    has_val = col_def.has_value(config)
                else:
                    has_val = bool(value) and value != "—"

                item = QTableWidgetItem(value)
                item.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)
                if has_val and col_def.color:
                    item.setForeground(QColor(col_def.color))
                elif not has_val and col_def.empty_color:
                    item.setForeground(QColor(col_def.empty_color))
                self._table.setItem(i, col_idx, item)

        for col_idx, col_def in enumerate(columns):
            self._table.setColumnWidth(col_idx, col_def.width)

        self._update_action_buttons()

    def _on_create(self) -> None:
        """Create a new config via input dialogs."""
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
        from src.utils.file_io import write_yaml
        write_yaml(filepath, config.to_dict())
        QMessageBox.information(self, "Succès", f"Configuration '{config.name}' créée.")
        self.refresh()

    def _on_edit(self) -> None:
        """Edit the selected config."""
        selected = self._get_selected()
        if selected is None:
            QMessageBox.warning(self, "Aucune sélection", "Veuillez sélectionner une configuration à modifier.")
            return
        row, config = selected

        dialog = ConfigEditDialog(config, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            edited = dialog.get_config()
            if edited is None:
                return

            # Remove the old file
            old_filepath_yaml = os.path.join(CONFIGS_DIR_PATH, f"{config.name}.yaml")
            old_filepath_yml = os.path.join(CONFIGS_DIR_PATH, f"{config.name}.yml")
            if os.path.exists(old_filepath_yaml):
                os.remove(old_filepath_yaml)
            if os.path.exists(old_filepath_yml):
                os.remove(old_filepath_yml)

            # Write the updated config
            new_filepath = os.path.join(CONFIGS_DIR_PATH, f"{edited.name}.yaml")
            from src.utils.file_io import write_yaml
            write_yaml(new_filepath, edited.to_dict())
            QMessageBox.information(self, "Succès", f"Configuration '{edited.name}' mise à jour.")
            self.refresh()

    def _on_delete(self) -> None:
        """Delete the selected config."""
        selected = self._get_selected()
        if selected is None:
            QMessageBox.warning(self, "Aucune sélection", "Veuillez sélectionner une configuration à supprimer.")
            return
        row, config = selected

        reply = QMessageBox.question(
            self,
            "Confirmer",
            f"Supprimer la configuration '{config.name}' ?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            filepath = os.path.join(CONFIGS_DIR_PATH, f"{config.name}.yaml")
            if os.path.exists(filepath):
                os.remove(filepath)
            filepath_yml = os.path.join(CONFIGS_DIR_PATH, f"{config.name}.yml")
            if os.path.exists(filepath_yml):
                os.remove(filepath_yml)
            QMessageBox.information(self, "Succès", f"Configuration '{config.name}' supprimée.")
            self.refresh()

    def get_configs(self) -> List[CVConfig]:
        """Return the current list of configs (backward compat)."""
        return self.get_items()  # type: ignore
