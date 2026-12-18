from __future__ import annotations

from dataclasses import replace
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
from src.utils.dates import (
    calculate_duration,
    format_weeks,
    parse_duration_weeks,
    validate_date_format,
)


def _make_project_descriptor(service: ProjectService) -> EntityDescriptor:
    """Build the entity descriptor for the Projects screen."""

    def _edit_project(old_project: Project, new_project: Project) -> None:
        service.edit_project(
            old_project.title,
            description=new_project.description,
            highlights=new_project.highlights,
            technologies=new_project.technologies,
            links=new_project.links,
            project_type=new_project.project_type,
            member_count=new_project.member_count,
            duration_weeks=new_project.duration_weeks,
            tags=new_project.tags,
            start_date=new_project.start_date,
            end_date=new_project.end_date,
        )

    def _set_project_type(project: Project, value: str) -> Project:
        project_types = {
            "personnel": "personal",
            "personal": "personal",
            "académique": "academic",
            "academique": "academic",
            "academic": "academic",
        }
        normalized = value.strip().lower()
        if normalized in ("", "—"):
            project_type = ""
        elif normalized in project_types:
            project_type = project_types[normalized]
        else:
            raise ValueError("Choisissez Personnel ou Académique pour le type du projet.")
        return replace(project, project_type=project_type)

    def _set_member_count(project: Project, value: str) -> Project:
        value = value.strip()
        if value in ("", "—"):
            return replace(project, member_count=None)
        try:
            member_count = int(value)
        except ValueError as error:
            raise ValueError("Le nombre de membres doit être un entier positif.") from error
        if member_count < 1:
            raise ValueError("Le nombre de membres doit être un entier positif.")
        return replace(project, member_count=member_count)

    def _set_duration(project: Project, value: str) -> Project:
        return replace(project, duration_weeks=parse_duration_weeks(value))

    def _set_project_date(project: Project, field: str, value: str) -> Project:
        value = value.strip()
        if field == "end_date" and value.lower() in ("présent", "present", "—"):
            value = ""
        if value and not validate_date_format(value):
            raise ValueError("Format de date invalide. Utilisez JJ-MM-AAAA ou MM-AAAA.")
        if field == "end_date":
            return replace(project, end_date=value or None)
        return replace(project, start_date=value)

    def _set_project_link(project: Project, key: str, value: str) -> Project:
        links = dict(project.links)
        value = value.strip()
        if value:
            links[key] = value
        else:
            links.pop(key, None)
        return replace(project, links=links)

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
                "Description", width=260,
                value=lambda e: e.description,
                has_value=lambda e: bool(e.description),
                edit_value=lambda e, value: replace(e, description=value.strip()),
            ),
            ColumnDef(
                "Technologies", width=180,
                value=lambda e: ", ".join(e.technologies) if e.technologies else "—",
                has_value=lambda e: bool(e.technologies),
                edit_value=lambda e, value: replace(
                    e,
                    technologies=[]
                    if value.strip() in ("", "—")
                    else [item.strip() for item in value.split(",") if item.strip()],
                ),
            ),
            ColumnDef(
                "Type", width=100,
                value=lambda e: {"academic": "Académique", "personal": "Personnel"}.get(e.project_type, "—"),
                has_value=lambda e: bool(e.project_type),
                edit_value=_set_project_type,
            ),
            ColumnDef(
                "Membres", width=90,
                value=lambda e: str(e.member_count) if e.member_count is not None else "—",
                has_value=lambda e: e.member_count is not None,
                edit_value=_set_member_count,
            ),
            ColumnDef(
                "Durée", width=100,
                value=lambda e: format_weeks(e.duration_weeks) or "—",
                has_value=lambda e: e.duration_weeks is not None,
                edit_value=_set_duration,
            ),
            ColumnDef(
                "Étiquettes", width=180,
                value=lambda e: ", ".join(e.tags) if e.tags else "—",
                has_value=lambda e: bool(e.tags),
                edit_value=lambda e, value: replace(
                    e,
                    tags=[]
                    if value.strip() in ("", "—")
                    else [tag.strip() for tag in value.split(",") if tag.strip()],
                ),
            ),
            ColumnDef(
                "Début", width=110,
                value=lambda e: e.start_date or "—",
                has_value=lambda e: bool(e.start_date),
                edit_value=lambda e, value: _set_project_date(e, "start_date", value),
            ),
            ColumnDef(
                "Fin", width=110,
                value=lambda e: e.end_date or "Présent",
                has_value=lambda e: bool(e.end_date),
                edit_value=lambda e, value: _set_project_date(e, "end_date", value),
            ),
            ColumnDef(
                "GitHub", width=180,
                value=lambda e: e.links.get("github", "—"),
                has_value=lambda e: bool(e.links.get("github")),
                edit_value=lambda e, value: _set_project_link(e, "github", value),
            ),
            ColumnDef(
                "Démo", width=180,
                value=lambda e: e.links.get("demo", "—"),
                has_value=lambda e: bool(e.links.get("demo")),
                edit_value=lambda e, value: _set_project_link(e, "demo", value),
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
            edit_fn=_edit_project,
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
                        highlights=new_project.highlights,
                        technologies=new_project.technologies,
                        tags=new_project.tags,
                        start_date=new_project.start_date,
                        end_date=new_project.end_date,
                        links=new_project.links,
                        project_type=new_project.project_type,
                        member_count=new_project.member_count,
                        duration_weeks=new_project.duration_weeks,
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
