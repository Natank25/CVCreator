from __future__ import annotations

from typing import Any, Dict, List, Optional

from PyQt6.QtWidgets import QDialog, QMessageBox

from src.models.project import Project
from src.services.project_service import ProjectService
from src.ui.widgets.entity_table import (
    ColumnDef,
    DialogConfig,
    EntityDescriptor,
    EntityTableScreenBase,
    ServiceStorage,
)
from src.ui.widgets.project_form import ProjectFormDialog
from src.utils.dates import format_date_display, calculate_duration


def _make_project_descriptor(service: ProjectService) -> EntityDescriptor:
    """Build the entity descriptor for the Projects screen."""

    def _dialog_kwargs(screen: EntityTableScreenBase, entity: Optional[Any]) -> Dict[str, Any]:
        # Collect all tags from current items for autocomplete
        all_tags: List[str] = []
        for p in screen.get_items():
            all_tags.extend(getattr(p, "tags", []))
        return {"existing_tags": list(set(all_tags))}

    return EntityDescriptor(
        title="Projets",
        columns=[
            ColumnDef(
                "Titre", width=160,
                value=lambda e: e.title,
                has_value=lambda e: bool(e.title),
            ),
            ColumnDef(
                "Type", width=100,
                value=lambda e: {"academic": "Académique", "personal": "Personnel"}.get(e.project_type, ""),
                has_value=lambda e: bool(e.project_type),
            ),
            ColumnDef(
                "Étiquettes", width=180,
                value=lambda e: ", ".join(e.tags) if e.tags else "—",
                has_value=lambda e: bool(e.tags),
            ),
            ColumnDef(
                "Période", width=160,
                value=lambda e: (
                    f"{format_date_display(e.start_date)} – {format_date_display(e.end_date) or 'Présent'}"
                    if e.start_date else "—"
                ),
                has_value=lambda e: bool(e.start_date),
            ),
            ColumnDef(
                "Durée", width=100,
                value=lambda e: calculate_duration(e.start_date, e.end_date),
                has_value=lambda e: bool(e.start_date),
            ),
        ],
        storage=ServiceStorage(
            list_fn=service.list_projects,
            add_fn=lambda item: None,  # overridden by _on_add
            edit_fn=lambda old, new: None,  # overridden by _on_edit
            delete_fn=lambda item: None,  # overridden by _on_delete
        ),
        dialog=DialogConfig(
            dialog_class=ProjectFormDialog,
            entity_key="project",
            getter="get_project",
            kwargs=_dialog_kwargs,
        ),
        delete_message=lambda e: f"Supprimer le projet '{e.title}' ?",
    )


# The service is injected at instantiation time via the compat wrapper


class ProjectsScreen(EntityTableScreenBase):
    """Screen for managing projects with a table and add/edit/delete buttons."""

    def __init__(self, project_service: ProjectService, parent=None):
        self._service = project_service
        # Build descriptor with service-bound functions
        descriptor = _make_project_descriptor(project_service)
        # Fix delete_fn to use title-based deletion
        descriptor.storage._delete_fn = lambda item: project_service.delete_project(item.title)  # type: ignore[attr-defined]
        super().__init__(descriptor, parent)

    def _on_add(self) -> None:
        """Override to catch ValueError from service layer."""
        desc = self._descriptor
        dialog_cfg = desc.dialog
        kwargs = {}
        if dialog_cfg.kwargs is not None:
            kwargs = dialog_cfg.kwargs(self, None)
        dialog = dialog_cfg.dialog_class(**kwargs, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            project = getattr(dialog, dialog_cfg.getter)()
            if project:
                try:
                    self._service.add_project(project)
                    self.refresh()
                except ValueError as e:
                    QMessageBox.warning(self, "Erreur", str(e))

    def _on_edit(self) -> None:
        """Override to catch ValueError from service layer."""
        desc = self._descriptor
        selected = self._get_selected()
        if selected is None:
            QMessageBox.information(self, "Info", "Sélectionnez un projet à modifier.")
            return
        row, project = selected  # type: Project

        dialog_cfg = desc.dialog
        kwargs = {}
        if dialog_cfg.kwargs is not None:
            kwargs = dialog_cfg.kwargs(self, project)
        kwargs[dialog_cfg.entity_key] = project
        dialog = dialog_cfg.dialog_class(**kwargs, parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            new_project = getattr(dialog, dialog_cfg.getter)()
            if new_project:
                try:
                    self._service.edit_project(
                        project.title,
                        description=new_project.description,
                        technologies=new_project.technologies,
                        tags=new_project.tags,
                        start_date=new_project.start_date,
                        end_date=new_project.end_date,
                        links=new_project.links,
                        project_type=new_project.project_type,
                    )
                    self.refresh()
                except ValueError as e:
                    QMessageBox.warning(self, "Erreur", str(e))

    def _on_delete(self) -> None:
        """Override to catch exceptions from service layer."""
        selected = self._get_selected()
        if selected is None:
            QMessageBox.information(self, "Info", "Sélectionnez un projet à supprimer.")
            return
        row, project = selected  # type: Project

        reply = QMessageBox.question(
            self,
            "Confirmer",
            f"Supprimer le projet '{project.title}' ?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self._service.delete_project(project.title)
                self.refresh()
            except Exception as e:
                QMessageBox.warning(self, "Erreur", f"Impossible de supprimer: {e}")

    def get_projects(self) -> List[Project]:
        """Return the current list of projects (backward compat)."""
        return self.get_items()  # type: ignore

    def get_all_tags(self) -> List[str]:
        """Return all tags from all projects (backward compat)."""
        all_tags: List[str] = []
        for p in self.get_items():
            all_tags.extend(getattr(p, "tags", []))
        return list(set(all_tags))
