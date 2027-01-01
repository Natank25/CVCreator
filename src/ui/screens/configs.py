from __future__ import annotations

import os
from dataclasses import replace
from typing import List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.models.config import CVConfig
from src.models.project import Project
from src.paths import CONFIGS_DIR_PATH, PERSONAL_FILE, PROJECTS_FILE, TEMPLATES_DIR_PATH
from src.services.config_service import ConfigService, validate_config_name
from src.services.personal_service import PersonalService
from src.services.project_service import ProjectService
from src.services.template_service import TemplateService
from src.ui.widgets.entity_table import (
    ColumnDef,
    DialogConfig,
    EntityDescriptor,
    EntityTableScreen,
    ServiceStorage,
    apply_table_style,
)
from src.ui.widgets.form_style import style_form_labels
from src.ui.widgets.window_sizing import set_default_window_size
from src.utils.dates import validate_date_format


class ConfigEditDialog(QDialog):
    """Dialog for editing a CV configuration."""

    def __init__(self, config: CVConfig, parent=None):
        super().__init__(parent)
        self._config = config
        self._result: Optional[CVConfig] = None
        (
            self._skills_by_group,
            self._projects,
            self._templates,
            self._personal_summary,
        ) = self._load_selection_options()
        self._project_description_overrides = dict(config.project_descriptions)
        self._project_original_descriptions = {
            project.title: project.description for project in self._projects
        }
        self._editing_project_title: Optional[str] = None
        self._skill_tree_group_items: dict[str, QTreeWidgetItem] = {}
        self._skill_tree_skill_items: dict[str, List[QTreeWidgetItem]] = {}
        self._technology_tree_project_items: dict[str, QTreeWidgetItem] = {}
        self._technology_tree_technology_items: dict[str, List[QTreeWidgetItem]] = {}
        self._setup_ui()
        self._fill_form()

    def _load_selection_options(self) -> tuple[
        dict[str, List[str]], List[Project], List[str], str
    ]:
        """Load available skills, projects, templates and the personal summary.

        Unreadable source files are reported once and treated as empty, so a
        config can still be edited.
        """
        problems: List[str] = []
        try:
            personal = PersonalService(PERSONAL_FILE).load_optional()
            skills_by_group = {
                group: sorted(set(skills))
                for group, skills in (personal.skills if personal else {}).items()
            }
            personal_summary = personal.summary if personal else ""
        except Exception as e:
            skills_by_group = {}
            personal_summary = ""
            problems.append(f"Informations personnelles: {e}")

        try:
            projects = ProjectService(PROJECTS_FILE).list_projects()
        except FileNotFoundError:
            projects = []
        except Exception as e:
            projects = []
            problems.append(f"Projets: {e}")

        if problems:
            QMessageBox.warning(
                self.parentWidget(),
                "Données illisibles",
                "Certaines données n'ont pas pu être chargées:\n" + "\n".join(problems),
            )

        templates = TemplateService(TEMPLATES_DIR_PATH).list_templates()
        return skills_by_group, projects, templates, personal_summary

    @staticmethod
    def _build_checklist(options: List[str], selected: List[str]) -> QListWidget:
        """Create a checklist with saved values retained if source data changed."""
        checklist = QListWidget()
        for value in sorted(set(options) | set(selected)):
            item = QListWidgetItem(value)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(
                Qt.CheckState.Checked if value in selected else Qt.CheckState.Unchecked
            )
            checklist.addItem(item)
        return checklist

    @staticmethod
    def _checked_values(checklist: QListWidget) -> List[str]:
        return [
            checklist.item(index).text()
            for index in range(checklist.count())
            if checklist.item(index).checkState() == Qt.CheckState.Checked
        ]

    def _build_skill_tree(self) -> QTreeWidget:
        """Build a tree of skill groups and their independently selectable skills."""
        tree = QTreeWidget()
        tree.setHeaderHidden(True)
        tree.setToolTip(
            "Les groupes et les compétences se sélectionnent indépendamment."
        )

        selected_groups = set(self._config.selected_skill_groups)
        selected_skills = set(self._config.selected_skills)
        groups = sorted(set(self._skills_by_group) | selected_groups)
        available_skills = {skill for skills in self._skills_by_group.values() for skill in skills}

        for group in groups:
            group_item = QTreeWidgetItem([group])
            group_item.setFlags(group_item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            group_item.setCheckState(
                0,
                Qt.CheckState.Checked if group in selected_groups else Qt.CheckState.Unchecked,
            )
            tree.addTopLevelItem(group_item)
            self._skill_tree_group_items[group] = group_item

            for skill in self._skills_by_group.get(group, []):
                skill_item = QTreeWidgetItem([skill])
                skill_item.setFlags(skill_item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                skill_item.setCheckState(
                    0,
                    Qt.CheckState.Checked if skill in selected_skills else Qt.CheckState.Unchecked,
                )
                group_item.addChild(skill_item)
                self._skill_tree_skill_items.setdefault(skill, []).append(skill_item)

        # Keep saved skills visible when they no longer exist in the source data.
        missing_skills = sorted(selected_skills - available_skills)
        if missing_skills:
            missing_group = QTreeWidgetItem(["Compétences enregistrées non classées"])
            tree.addTopLevelItem(missing_group)
            for skill in missing_skills:
                skill_item = QTreeWidgetItem([skill])
                skill_item.setFlags(skill_item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                skill_item.setCheckState(0, Qt.CheckState.Checked)
                missing_group.addChild(skill_item)
                self._skill_tree_skill_items.setdefault(skill, []).append(skill_item)

        tree.expandAll()
        tree.itemChanged.connect(self._sync_skill_tree_duplicates)
        return tree

    def _sync_skill_tree_duplicates(self, item: QTreeWidgetItem, column: int) -> None:
        """Keep the checkbox state of duplicate skill names consistent across groups."""
        skill = item.text(0)
        items = self._skill_tree_skill_items.get(skill, [])
        if column != 0 or len(items) < 2 or item not in items:
            return

        state = item.checkState(0)
        self._skills_tree.blockSignals(True)
        for duplicate in items:
            duplicate.setCheckState(0, state)
        self._skills_tree.blockSignals(False)

    def _checked_skill_groups(self) -> List[str]:
        return [
            group
            for group, item in self._skill_tree_group_items.items()
            if item.checkState(0) == Qt.CheckState.Checked
        ]

    def _checked_skills(self) -> List[str]:
        return sorted(
            skill
            for skill, items in self._skill_tree_skill_items.items()
            if items and items[0].checkState(0) == Qt.CheckState.Checked
        )

    def _build_technology_tree(self) -> QTreeWidget:
        """Build a collapsible project tree with independently selectable technologies."""
        tree = QTreeWidget()
        tree.setHeaderHidden(True)
        tree.setToolTip("Dépliez un projet pour sélectionner ses technologies.")

        selected_technologies = set(self._config.selected_technologies)
        available_technologies = {
            technology for project in self._projects for technology in project.technologies
        }

        for project in self._projects:
            project_item = QTreeWidgetItem([project.title])
            project_item.setFlags(
                project_item.flags() & ~Qt.ItemFlag.ItemIsUserCheckable
            )
            tree.addTopLevelItem(project_item)
            self._technology_tree_project_items[project.title] = project_item

            for technology in project.technologies:
                technology_item = QTreeWidgetItem([technology])
                technology_item.setFlags(
                    technology_item.flags() | Qt.ItemFlag.ItemIsUserCheckable
                )
                technology_item.setCheckState(
                    0,
                    Qt.CheckState.Checked
                    if technology in selected_technologies
                    else Qt.CheckState.Unchecked,
                )
                project_item.addChild(technology_item)
                self._technology_tree_technology_items.setdefault(technology, []).append(
                    technology_item
                )

        missing_technologies = sorted(selected_technologies - available_technologies)
        if missing_technologies:
            missing_project = QTreeWidgetItem(["Technologies enregistrées non associées"])
            missing_project.setFlags(
                missing_project.flags() & ~Qt.ItemFlag.ItemIsUserCheckable
            )
            tree.addTopLevelItem(missing_project)
            for technology in missing_technologies:
                technology_item = QTreeWidgetItem([technology])
                technology_item.setFlags(
                    technology_item.flags() | Qt.ItemFlag.ItemIsUserCheckable
                )
                technology_item.setCheckState(0, Qt.CheckState.Checked)
                missing_project.addChild(technology_item)
                self._technology_tree_technology_items.setdefault(technology, []).append(
                    technology_item
                )

        tree.expandAll()
        tree.itemChanged.connect(self._sync_technology_tree_duplicates)
        return tree

    def _sync_technology_tree_duplicates(
        self, item: QTreeWidgetItem, column: int
    ) -> None:
        """Keep duplicate technology names selected consistently across projects."""
        technology = item.text(0)
        items = self._technology_tree_technology_items.get(technology, [])
        if column != 0 or len(items) < 2 or item not in items:
            return

        state = item.checkState(0)
        self._technologies_tree.blockSignals(True)
        for duplicate in items:
            duplicate.setCheckState(0, state)
        self._technologies_tree.blockSignals(False)

    def _checked_technologies(self) -> List[str]:
        return sorted(
            technology
            for technology, items in self._technology_tree_technology_items.items()
            if items and items[0].checkState(0) == Qt.CheckState.Checked
        )

    def _build_project_descriptions(self) -> QWidget:
        """Build controls for config-specific project description overrides."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(8, 8, 8, 8)

        layout.addWidget(
            QLabel("Ces descriptions s'appliquent uniquement à cette configuration.")
        )
        self._description_project_combo = QComboBox()
        project_titles = set(self._project_original_descriptions)
        project_titles.update(self._project_description_overrides)
        for title in sorted(project_titles):
            self._description_project_combo.addItem(title, title)
        layout.addWidget(self._description_project_combo)

        self._description_input = QPlainTextEdit()
        self._description_input.setPlaceholderText("Description du projet")
        layout.addWidget(self._description_input, 1)

        self._description_project_combo.currentIndexChanged.connect(
            self._on_description_project_selected
        )
        self._load_description_for_selected_project()
        return widget

    def _save_current_project_description(self) -> None:
        """Keep the current editor value when switching projects or saving."""
        title = self._editing_project_title
        if title is None:
            return

        description = self._description_input.toPlainText()
        original = self._project_original_descriptions.get(title)
        if original is not None:
            if description == original:
                self._project_description_overrides.pop(title, None)
            else:
                self._project_description_overrides[title] = description
        elif title in self._project_description_overrides:
            if description != self._project_description_overrides[title]:
                self._project_description_overrides[title] = description
        else:
            self._project_description_overrides[title] = description

    def _on_description_project_selected(self, _index: int) -> None:
        self._save_current_project_description()
        self._load_description_for_selected_project()

    def _load_description_for_selected_project(self) -> None:
        """Load the selected project's override or its source description."""
        title = self._description_project_combo.currentData()
        self._editing_project_title = title
        if title is None:
            self._description_input.clear()
            self._description_input.setEnabled(False)
            return

        self._description_input.setEnabled(True)
        description = self._project_description_overrides.get(
            title,
            self._project_original_descriptions.get(title, ""),
        )
        self._description_input.setPlainText(description)

    def _build_summary(self) -> QWidget:
        """Build the editor for this config's summary override."""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(8, 8, 8, 8)

        layout.addWidget(
            QLabel(
                "Ce résumé remplace celui des informations personnelles sur ce CV.\n"
                "Laissez vide pour garder le résumé des informations personnelles."
            )
        )
        self._summary_input = QPlainTextEdit()
        self._summary_input.setPlaceholderText(
            self._personal_summary or "Résumé propre à cette configuration"
        )
        self._summary_input.setPlainText(self._config.summary)
        layout.addWidget(self._summary_input, 1)
        return widget

    def _summary_override(self) -> str:
        """Return the entered summary, or '' when it matches the personal one."""
        summary = self._summary_input.toPlainText().strip()
        return "" if summary == self._personal_summary.strip() else summary

    def _setup_ui(self) -> None:
        """Set up the dialog UI."""
        self.setWindowTitle(
            f"Modifier: {self._config.name}" if self._config.name else "Nouvelle configuration"
        )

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
        self._template_input = QComboBox()
        self._template_input.setPlaceholderText("Aucun modèle HTML disponible")
        for template in self._templates:
            self._template_input.addItem(template, template)
        if self._config.name and self._config.template not in self._templates:
            self._template_input.addItem(
                f"{self._config.template} (indisponible)", self._config.template
            )
        form_layout.addRow("Modèle:", self._template_input)

        selections = QTabWidget()
        project_titles = [project.title for project in self._projects]
        self._projects_input = self._build_checklist(
            project_titles, self._config.selected_projects
        )
        project_tags = sorted(
            {
                tag.strip().lower()
                for project in self._projects
                for tag in project.tags
                if tag.strip()
            }
        )
        self._detailed_input = self._build_checklist(
            project_titles, self._config.detailed_projects
        )
        self._detailed_input.setToolTip(
            "Projets affichés avec leurs points clés. Non cochés : points clés masqués."
        )
        self._tags_input = self._build_checklist(
            project_tags, [tag.lower() for tag in self._config.filter_tags]
        )
        self._skills_tree = self._build_skill_tree()
        self._technologies_tree = self._build_technology_tree()
        self._project_descriptions = self._build_project_descriptions()
        self._summary_tab = self._build_summary()
        selections.addTab(self._projects_input, "Projets")
        selections.addTab(self._tags_input, "Étiquettes")
        selections.addTab(self._skills_tree, "Compétences")
        selections.addTab(self._technologies_tree, "Technologies projet")
        selections.addTab(self._project_descriptions, "Descriptions")
        selections.addTab(self._detailed_input, "Points clés")
        selections.addTab(self._summary_tab, "Résumé")
        form_layout.addRow("Sélections:", selections)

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

        style_form_labels(form_layout, self._name_input)
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)

        # Buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        set_default_window_size(self, 820, 780, 680, 650)

    def _fill_form(self) -> None:
        """Fill form fields with existing config data."""
        self._name_input.setText(self._config.name)
        template_index = self._template_input.findData(self._config.template)
        if template_index >= 0:
            self._template_input.setCurrentIndex(template_index)
        if self._config.date_range:
            self._date_start_input.setText(self._config.date_range.get("start", ""))
            self._date_end_input.setText(self._config.date_range.get("end", ""))

    def _on_accept(self) -> None:
        """Validate and accept the dialog."""
        try:
            name = validate_config_name(self._name_input.text())
        except ValueError as e:
            QMessageBox.warning(self, "Erreur", str(e))
            return

        template = self._template_input.currentData()
        if not template:
            QMessageBox.warning(self, "Erreur", "Aucun modèle HTML disponible.")
            return

        filter_tags = [tag.lower() for tag in self._checked_values(self._tags_input)]
        selected_projects = self._checked_values(self._projects_input)
        self._save_current_project_description()

        start_date = self._date_start_input.text().strip()
        end_date = self._date_end_input.text().strip()
        for label, value in (("début", start_date), ("fin", end_date)):
            if value and not validate_date_format(value):
                QMessageBox.warning(
                    self, "Erreur",
                    f"Date de {label} invalide. Utilisez JJ-MM-AAAA ou MM-AAAA.",
                )
                return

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
            selected_skill_groups=self._checked_skill_groups(),
            selected_skills=self._checked_skills(),
            selected_technologies=self._checked_technologies(),
            date_range=date_range,
            project_descriptions=dict(self._project_description_overrides),
            detailed_projects=self._checked_values(self._detailed_input),
            summary=self._summary_override(),
        )
        self.accept()

    def get_config(self) -> Optional[CVConfig]:
        """Return the edited config if accepted."""
        return self._result


def _config_service() -> ConfigService:
    """Return a service for the (possibly patched) configs directory."""
    return ConfigService(CONFIGS_DIR_PATH)


_configs_storage = ServiceStorage(
    list_fn=lambda: _config_service().list_configs(),
    add_fn=lambda config: _config_service().save_config(config),
    edit_fn=lambda old, new: _config_service().save_config(new, previous_name=old.name),
    delete_fn=lambda config: _config_service().delete_config(config.name),
)


def _set_config_name(config: CVConfig, value: str) -> CVConfig:
    return replace(config, name=validate_config_name(value))


def _set_config_template(config: CVConfig, value: str) -> CVConfig:
    template = value.strip()
    if not template or not os.path.isfile(os.path.join(TEMPLATES_DIR_PATH, f"{template}.html")):
        raise ValueError("Choisissez un modèle HTML existant.")
    return replace(config, template=template)


def _set_config_list(config: CVConfig, field: str, value: str) -> CVConfig:
    values = [] if value.strip() in ("", "—") else [item.strip() for item in value.split(",") if item.strip()]
    return replace(config, **{field: values})

_BaseConfigsScreen = EntityTableScreen(EntityDescriptor(
    title="Configurations Sauvegardées",
    columns=[
        ColumnDef(
            "Nom", width=160, color="#cdd6f4",
            value=lambda e: e.name,
            has_value=lambda e: bool(e.name),
            edit_value=_set_config_name,
        ),
        ColumnDef(
            "Modèle", width=100, color="#89b4fa",
            value=lambda e: e.template,
            has_value=lambda e: bool(e.template),
            edit_value=_set_config_template,
        ),
        ColumnDef(
            "Étiquettes", width=180, color="#a6e3a1",
            value=lambda e: ", ".join(e.filter_tags) if e.filter_tags else "—",
            has_value=lambda e: bool(e.filter_tags),
            edit_value=lambda e, value: _set_config_list(e, "filter_tags", value),
        ),
        ColumnDef(
            "Projets", width=220, color="#f9e2af",
            value=lambda e: ", ".join(e.selected_projects) if e.selected_projects else "—",
            has_value=lambda e: bool(e.selected_projects),
            edit_value=lambda e, value: _set_config_list(e, "selected_projects", value),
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

        self._edit_btn = QPushButton("⚙️  Sélections avancées")
        self._edit_btn.setObjectName("secondary")
        self._edit_btn.setToolTip("Modifier les groupes de compétences, compétences et technologies sélectionnés.")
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
        self._configure_inline_editing()
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self._table.setAlternatingRowColors(True)
        self._table.horizontalHeader().setStretchLastSection(True)
        apply_table_style(
            self._table,
            "Aucune configuration sauvegardée.\nCliquez sur « Créer » pour en ajouter une.",
        )
        self._table.itemSelectionChanged.connect(self._on_selection_changed_compat)
        layout.addWidget(self._table)

        self._status_label = QLabel("Sélectionnez une configuration pour voir les détails.")
        self._status_label.setObjectName("configs_status")
        layout.addWidget(self._status_label)

        self._update_action_buttons()

    def refresh(self) -> None:
        """Reload configs and report any file that could not be read."""
        super().refresh()
        service = _config_service()
        service.list_configs()
        if service.load_errors and self._status_label is not None:
            details = "; ".join(f"{name}: {error}" for name, error in service.load_errors)
            self._status_label.setText(f"⚠️ Configurations illisibles ignorées — {details}")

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
        self._table.blockSignals(True)
        self._table.setRowCount(len(self._items))

        if not self._items:
            self._status_label.setText("Aucune configuration sauvegardée.")
            self._table.blockSignals(False)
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
                if col_def.edit_value is not None:
                    item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
                if has_val and col_def.color:
                    item.setForeground(QColor(col_def.color))
                elif not has_val and col_def.empty_color:
                    item.setForeground(QColor(col_def.empty_color))
                self._table.setItem(i, col_idx, item)

        for col_idx, col_def in enumerate(columns):
            self._table.setColumnWidth(col_idx, col_def.width)

        self._table.blockSignals(False)
        self._on_selection_changed_compat()

    def _on_create(self) -> None:
        """Create a new config with the same full editor used for updates."""
        dialog = ConfigEditDialog(CVConfig(name=""), self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        config = dialog.get_config()
        if config is None:
            return

        try:
            config = _config_service().save_config(config)
        except (OSError, ValueError) as e:
            QMessageBox.warning(self, "Erreur", str(e))
            return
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

            try:
                edited = _config_service().save_config(edited, previous_name=config.name)
            except (OSError, ValueError) as e:
                QMessageBox.warning(self, "Erreur", str(e))
                return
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
            try:
                _config_service().delete_config(config.name)
            except OSError as e:
                QMessageBox.warning(self, "Erreur", str(e))
                return
            QMessageBox.information(self, "Succès", f"Configuration '{config.name}' supprimée.")
            self.refresh()

    def get_configs(self) -> List[CVConfig]:
        """Return the current list of configs (backward compat)."""
        return self.get_items()  # type: ignore
