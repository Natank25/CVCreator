from __future__ import annotations

from abc import abstractmethod
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple, Type

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QMessageBox,
    QStyledItemDelegate,
)

@dataclass
class ColumnDef:
    """Defines a single table column."""

    header: str
    width: int = 120
    color: Optional[str] = None
    empty_color: Optional[str] = "#585b70"
    # Lambda that extracts the display string from an entity
    value: Optional[Callable[[Any], str]] = None
    # Lambda that checks whether the cell has a meaningful value
    has_value: Optional[Callable[[Any], bool]] = None
    # Lambda that returns a replacement entity after an inline edit
    edit_value: Optional[Callable[[Any, str], Any]] = None


class _CellBoundedEditorDelegate(QStyledItemDelegate):
    """Keep inline editors within their table cells, even for long values."""

    def createEditor(self, parent, option, index):
        editor = super().createEditor(parent, option, index)
        editor.setMaximumWidth(option.rect.width())
        editor.setStyleSheet("padding: 0px 4px;")
        return editor

    def updateEditorGeometry(self, editor, option, index) -> None:
        editor.setMaximumWidth(option.rect.width())
        editor.setGeometry(option.rect)


@dataclass
class DialogConfig:
    """Describes how to open and extract results from a form dialog."""

    dialog_class: Type[QDialog]
    # Keyword argument name when passing an existing entity for editing
    entity_key: str = "entity"
    # Method name on the dialog that returns the result entity
    getter: str = "get_result"
    # Callable that returns additional kwargs for the dialog constructor
    # Receives (screen_instance, entity_or_None)
    kwargs: Optional[Callable[["EntityTableScreenBase", Optional[Any]], Dict[str, Any]]] = None


class Storage:
    """Abstract storage backend for entity CRUD operations."""

    @abstractmethod
    def load(self) -> List[Any]:
        """Load all entities."""
        ...

    @abstractmethod
    def save_all(self, items: List[Any]) -> None:
        """Persist the full list of entities."""
        ...

    def add(self, item: Any) -> None:
        """Add a new entity. Default implementation loads, appends, and saves."""
        items = self.load()
        items.append(item)
        self.save_all(items)

    def edit(self, old_item: Any, new_item: Any, items: List[Any]) -> None:
        """Edit an entity in place. Default implementation finds by identity and replaces."""
        try:
            idx = items.index(old_item)
            items[idx] = new_item
        except ValueError:
            pass
        self.save_all(items)

    def delete(self, item: Any, items: List[Any]) -> None:
        """Delete an entity. Default implementation removes by identity and saves."""
        try:
            items.remove(item)
        except ValueError:
            pass
        self.save_all(items)


class YamlListStorage(Storage):
    """
    Storage for entities stored as a list under a key in a single YAML file.
    
    Used by: Experience, Education (both stored in personal.yaml)
    """

    def __init__(
        self,
        yaml_file: str,
        key: str,
        to_dict: Callable[[Any], Dict[str, Any]] = lambda e: e.to_dict(),
        from_dict: Callable[[Dict[str, Any]], Any] = lambda d: None,  # type: ignore
    ):
        """
        Args:
            yaml_file: Path to the YAML file.
            key: The top-level key under which the entity list is stored.
            to_dict: Converts an entity to a dict for serialization.
            from_dict: Converts a dict from the file back to an entity.
        """
        self._yaml_file = yaml_file
        self._key = key
        self._to_dict = to_dict
        self._from_dict = from_dict

    def load(self) -> List[Any]:
        from src.utils.file_io import read_yaml
        data = read_yaml(self._yaml_file)
        if data and self._key in data:
            return [self._from_dict(item) for item in data[self._key]]
        return []

    def save_all(self, items: List[Any]) -> None:
        from src.utils.file_io import read_yaml, write_yaml
        data = read_yaml(self._yaml_file) or {}
        data[self._key] = [self._to_dict(item) for item in items]
        write_yaml(self._yaml_file, data)


class YamlDirStorage(Storage):
    """
    Storage for entities stored as individual YAML files in a directory.
    
    Used by: Configs (one file per config in configs/)
    """

    def __init__(
        self,
        directory: str,
        name_attr: str = "name",
        to_dict: Callable[[Any], Dict[str, Any]] = lambda e: e.to_dict(),
        from_dict: Callable[[Dict[str, Any]], Any] = lambda d: None,  # type: ignore
    ):
        """
        Args:
            directory: Path to the directory containing entity YAML files.
            name_attr: Attribute name on the entity that determines the filename.
            to_dict: Converts an entity to a dict for serialization.
            from_dict: Converts a dict from the file back to an entity.
        """
        self._directory = directory
        self._name_attr = name_attr
        self._to_dict = to_dict
        self._from_dict = from_dict

    def load(self) -> List[Any]:
        import os
        from src.utils.file_io import read_yaml
        entities = []
        if not os.path.isdir(self._directory):
            return entities
        for filename in os.listdir(self._directory):
            if filename.endswith(".yaml") or filename.endswith(".yml"):
                filepath = os.path.join(self._directory, filename)
                try:
                    data = read_yaml(filepath)
                    if data:
                        entities.append(self._from_dict(data))
                except Exception:
                    pass
        return entities

    def save_all(self, items: List[Any]) -> None:
        import os
        from src.utils.file_io import write_yaml
        # Delete all existing YAML files, then rewrite from items
        if os.path.isdir(self._directory):
            for filename in os.listdir(self._directory):
                if filename.endswith(".yaml") or filename.endswith(".yml"):
                    os.remove(os.path.join(self._directory, filename))
        for item in items:
            name = getattr(item, self._name_attr)
            filepath = os.path.join(self._directory, f"{name}.yaml")
            write_yaml(filepath, self._to_dict(item))

    def edit(self, old_item: Any, new_item: Any, items: List[Any]) -> None:
        """Update one YAML entity, preserving unrelated files in the directory."""
        import os

        old_name = str(getattr(old_item, self._name_attr))
        new_name = str(getattr(new_item, self._name_attr)).strip()
        if (
            not old_name
            or "/" in old_name
            or "\\" in old_name
            or not new_name
            or "/" in new_name
            or "\\" in new_name
        ):
            raise ValueError("Le nom ne peut pas être vide ni contenir de séparateur de chemin.")

        if any(
            item is not old_item
            and str(getattr(item, self._name_attr)).casefold() == new_name.casefold()
            for item in items
        ):
            raise ValueError(f"Une configuration nommée '{new_name}' existe déjà.")

        old_paths = [
            os.path.join(self._directory, f"{old_name}{extension}")
            for extension in (".yaml", ".yml")
            if os.path.exists(os.path.join(self._directory, f"{old_name}{extension}"))
        ]
        new_path = os.path.join(self._directory, f"{new_name}.yaml")
        if os.path.exists(new_path) and new_path not in old_paths:
            raise ValueError(f"Une configuration nommée '{new_name}' existe déjà.")

        from src.utils.file_io import write_yaml

        write_yaml(new_path, self._to_dict(new_item))
        for old_path in old_paths:
            if old_path != new_path:
                os.remove(old_path)

        try:
            items[items.index(old_item)] = new_item
        except ValueError:
            pass


class ServiceStorage(Storage):
    """
    Storage backed by a service layer that handles CRUD via method calls.
    
    Used by: Projects (ProjectService handles add/edit/delete)
    """

    def __init__(
        self,
        list_fn: Callable[[], List[Any]],
        add_fn: Callable[[Any], None],
        edit_fn: Callable[[Any, Any], None],
        delete_fn: Callable[[Any], None],
    ):
        """
        Args:
            list_fn: Callable that returns the full list of entities.
            add_fn: Callable that adds a new entity.
            edit_fn: Callable(old_entity, new_entity) that edits an entity.
            delete_fn: Callable that deletes an entity.
        """
        self._list_fn = list_fn
        self._add_fn = add_fn
        self._edit_fn = edit_fn
        self._delete_fn = delete_fn

    def load(self) -> List[Any]:
        return self._list_fn()

    def save_all(self, items: List[Any]) -> None:
        # No-op: service layer handles persistence per-operation
        pass

    def add(self, item: Any) -> None:
        self._add_fn(item)

    def edit(self, old_item: Any, new_item: Any, items: List[Any]) -> None:
        self._edit_fn(old_item, new_item)

    def delete(self, item: Any, items: List[Any]) -> None:
        self._delete_fn(item)


@dataclass
class EntityDescriptor:
    """
    Describes everything needed to build an entity table screen.

    Pass an instance to the `EntityTableScreen()` factory to produce a ready-to-use
    QWidget subclass with table display, toolbar, and full CRUD support.
    """

    title: str
    columns: List[ColumnDef]
    storage: Storage
    dialog: DialogConfig
    delete_message: Callable[[Any], str] = lambda e: "Supprimer cet élément ?"
    # Optional: override the default CRUD actions entirely
    on_add: Optional[Callable[["EntityTableScreenBase", Any], None]] = None
    on_edit: Optional[Callable[["EntityTableScreenBase", Any, Any], None]] = None
    on_delete: Optional[Callable[["EntityTableScreenBase", Any], None]] = None
    # Optional: custom UI setup hook (e.g. adding a status bar)
    setup_ui_hook: Optional[Callable[["EntityTableScreenBase"], None]] = None
    # Optional: table object name for stylesheet targeting
    table_object_name: str = ""


class EntityTableScreenBase(QWidget):
    """
    Base QWidget class generated by the `EntityTableScreen` factory.

    Provides the shared table UI, toolbar, selection handling, and CRUD actions.
    Do not subclass directly — use the `EntityTableScreen(descriptor)` factory instead.
    """

    def __init__(self, descriptor: EntityDescriptor, parent=None):
        super().__init__(parent)
        self._descriptor = descriptor
        self._items: List[Any] = []
        self._table: Optional[QTableWidget] = None
        self._edit_btn: Optional[QPushButton] = None
        self._delete_btn: Optional[QPushButton] = None
        self._setup_ui()
        self.refresh()

    # ------------------------------------------------------------------ #
    #  UI setup
    # ------------------------------------------------------------------ #

    def _setup_ui(self) -> None:
        """Set up the screen UI."""
        desc = self._descriptor
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # Section title
        title = QLabel(desc.title)
        title.setObjectName("section_title")
        layout.addWidget(title)

        # Toolbar
        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)

        self._add_btn = QPushButton("➕  Ajouter")
        self._add_btn.setObjectName("primary")
        self._add_btn.clicked.connect(self._on_add)
        toolbar.addWidget(self._add_btn)

        self._delete_btn = QPushButton("🗑️  Supprimer")
        self._delete_btn.setObjectName("danger")
        self._delete_btn.clicked.connect(self._on_delete)
        toolbar.addWidget(self._delete_btn)

        toolbar.addStretch()

        self._refresh_btn = QPushButton("🔄  Actualiser")
        self._refresh_btn.clicked.connect(self.refresh)
        toolbar.addWidget(self._refresh_btn)

        layout.addLayout(toolbar)

        # Table
        columns = desc.columns
        self._table = QTableWidget()
        if desc.table_object_name:
            self._table.setObjectName(desc.table_object_name)
        self._table.setColumnCount(len(columns))
        self._table.setHorizontalHeaderLabels([col.header for col in columns])
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._configure_inline_editing()
        self._table.setAlternatingRowColors(True)
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.selectionModel().selectionChanged.connect(self._on_selection_changed)
        layout.addWidget(self._table)

        # Custom UI hook (e.g. status bar)
        if desc.setup_ui_hook is not None:
            desc.setup_ui_hook(self)

        self._update_action_buttons()

    # ------------------------------------------------------------------ #
    #  Data management
    # ------------------------------------------------------------------ #

    def refresh(self) -> None:
        """Reload items and update the table."""
        try:
            self._items = self._descriptor.storage.load()
        except Exception as e:
            QMessageBox.warning(self, "Erreur", f"Impossible de charger les données: {e}")
            return
        self._update_table()

    def _update_table(self) -> None:
        """Update the table with current items."""
        assert self._table is not None
        columns = self._descriptor.columns
        self._table.blockSignals(True)
        self._table.setRowCount(len(self._items))

        for i, entity in enumerate(self._items):
            for col_idx, col_def in enumerate(columns):
                value = "—"
                has_val = False
                if col_def.value is not None:
                    value = col_def.value(entity)
                if col_def.has_value is not None:
                    has_val = col_def.has_value(entity)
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
        self._update_action_buttons()

    def _configure_inline_editing(self) -> None:
        """Enable editing only for columns that define an update callback."""
        assert self._table is not None
        self._table.setEditTriggers(
            QTableWidget.EditTrigger.DoubleClicked
            | QTableWidget.EditTrigger.EditKeyPressed
        )
        self._table.setTextElideMode(Qt.TextElideMode.ElideRight)
        self._table.setWordWrap(False)
        self._table.setItemDelegate(_CellBoundedEditorDelegate(self._table))
        self._table.setToolTip("Double-cliquez sur une cellule modifiable ou appuyez sur F2.")
        self._table.itemChanged.connect(self._on_item_changed)

    def _on_item_changed(self, item: QTableWidgetItem) -> None:
        """Persist a changed cell through the configured storage backend."""
        row, column = item.row(), item.column()
        if row < 0 or row >= len(self._items):
            return
        if column < 0 or column >= len(self._descriptor.columns):
            return

        edit_value = self._descriptor.columns[column].edit_value
        if edit_value is None:
            return

        old_entity = self._items[row]
        try:
            new_entity = edit_value(old_entity, item.text())
            if new_entity != old_entity:
                self._descriptor.storage.edit(old_entity, new_entity, self._items)
            self.refresh()
        except Exception as error:
            QMessageBox.warning(self, "Erreur", f"Impossible d'enregistrer la modification: {error}")
            self.refresh()

    # ------------------------------------------------------------------ #
    #  Selection handling
    # ------------------------------------------------------------------ #

    def _on_selection_changed(self) -> None:
        assert self._table is not None
        selection_model = self._table.selectionModel()
        if not selection_model.hasSelection():
            selection_model.clearCurrentIndex()
        self._update_action_buttons()

    def _update_action_buttons(self) -> None:
        assert self._table is not None
        has_selection = len(self._table.selectedItems()) > 0
        if self._edit_btn:
            self._edit_btn.setEnabled(has_selection)
        if self._delete_btn:
            self._delete_btn.setEnabled(has_selection)

    def _get_selected(self) -> Optional[Tuple[int, Any]]:
        assert self._table is not None
        current_row = self._table.currentRow()
        if current_row < 0 or current_row >= len(self._items):
            return None
        return (current_row, self._items[current_row])

    # ------------------------------------------------------------------ #
    #  CRUD actions
    # ------------------------------------------------------------------ #

    def _on_add(self) -> None:
        desc = self._descriptor
        dialog_cfg = desc.dialog
        kwargs = {}
        if dialog_cfg.kwargs is not None:
            kwargs = dialog_cfg.kwargs(self, None)
        dialog = dialog_cfg.dialog_class(**kwargs, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            entity = getattr(dialog, dialog_cfg.getter)()
            if entity:
                desc.storage.add(entity)
                self.refresh()

    def _on_edit(self) -> None:
        desc = self._descriptor
        selected = self._get_selected()
        if selected is None:
            QMessageBox.information(self, "Info", "Sélectionnez un élément à modifier.")
            return
        row, entity = selected

        dialog_cfg = desc.dialog
        kwargs = {}
        if dialog_cfg.kwargs is not None:
            kwargs = dialog_cfg.kwargs(self, entity)
        kwargs[dialog_cfg.entity_key] = entity
        dialog = dialog_cfg.dialog_class(**kwargs, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            new_entity = getattr(dialog, dialog_cfg.getter)()
            if new_entity:
                desc.storage.edit(entity, new_entity, self._items)
                self.refresh()

    def _on_delete(self) -> None:
        desc = self._descriptor
        selected = self._get_selected()
        if selected is None:
            QMessageBox.information(self, "Info", "Sélectionnez un élément à supprimer.")
            return
        row, entity = selected

        reply = QMessageBox.question(
            self,
            "Confirmer",
            desc.delete_message(entity),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            desc.storage.delete(entity, self._items)
            self.refresh()

    # ------------------------------------------------------------------ #
    #  Public accessors
    # ------------------------------------------------------------------ #

    def get_items(self) -> List[Any]:
        """Return the current list of entities."""
        return list(self._items)


def EntityTableScreen(descriptor: EntityDescriptor) -> Type[EntityTableScreenBase]:
    """
    Factory that produces a QWidget subclass from an EntityDescriptor.

    Usage:
        ExperienceScreen = EntityTableScreen(EntityDescriptor(
            title="Expérience Professionnelle",
            columns=[...],
            storage=...,
            dialog=...,
            delete_message=lambda e: f"Supprimer '{e.position}' ?",
        ))
    """

    # Build a dynamic class name from the descriptor title
    class_name = descriptor.title.replace(" ", "").replace("é", "e").replace("è", "e")
    if not class_name.endswith("Screen"):
        class_name += "Screen"

    # Create the class dynamically
    cls = type(
        class_name,
        (EntityTableScreenBase,),
        {
            "_descriptor": descriptor,
            "__init__": lambda self, parent=None: EntityTableScreenBase.__init__(self, descriptor, parent),
        },
    )
    return cls
