from __future__ import annotations

from typing import List

from src.models.personal import Experience
from src.ui.widgets.entity_table import (
    ColumnDef,
    DialogConfig,
    EntityDescriptor,
    EntityTableScreen,
    YamlListStorage,
)
from src.ui.widgets.experience_form import ExperienceFormDialog
from src.utils.dates import format_date_display, calculate_duration
from src.cli.options import PERSONAL_FILE

_experience_storage = YamlListStorage(
    yaml_file=PERSONAL_FILE,
    key="experience",
    from_dict=Experience.from_dict,
)

_BaseExperienceScreen = EntityTableScreen(EntityDescriptor(
    title="Expérience Professionnelle",
    columns=[
        ColumnDef(
            "Poste", width=160,
            value=lambda e: e.position,
            has_value=lambda e: bool(e.position),
        ),
        ColumnDef(
            "Entreprise", width=160,
            value=lambda e: e.company,
            has_value=lambda e: bool(e.company),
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
        ColumnDef(
            "Description", width=200,
            value=lambda e: (e.description or "")[:50] + ("..." if len(e.description or "") > 50 else ""),
            has_value=lambda e: bool(e.description),
        ),
    ],
    storage=_experience_storage,
    dialog=DialogConfig(
        dialog_class=ExperienceFormDialog,
        entity_key="experience",
        getter="get_experience",
    ),
    delete_message=lambda e: f"Supprimer '{e.position} chez {e.company}' ?",
))


class ExperienceScreen(_BaseExperienceScreen):
    """Screen for managing experience entries."""

    def get_experiences(self) -> List[Experience]:
        """Return the current list of experience entries (backward compat)."""
        return self.get_items()
