from __future__ import annotations

from dataclasses import replace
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
from src.utils.dates import calculate_duration, validate_date_format
from src.cli.options import PERSONAL_FILE


def _set_experience_date(experience: Experience, field: str, value: str) -> Experience:
    value = value.strip()
    if field == "end_date" and value.lower() in ("présent", "present", "—"):
        value = ""
    if value and not validate_date_format(value):
        raise ValueError("Format de date invalide. Utilisez JJ-MM-AAAA ou MM-AAAA.")
    return replace(experience, **{field: value})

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
            edit_value=lambda e, value: replace(e, position=value.strip()),
        ),
        ColumnDef(
            "Entreprise", width=160,
            value=lambda e: e.company,
            has_value=lambda e: bool(e.company),
            edit_value=lambda e, value: replace(e, company=value.strip()),
        ),
        ColumnDef(
            "Début", width=110,
            value=lambda e: e.start_date or "—",
            has_value=lambda e: bool(e.start_date),
            edit_value=lambda e, value: _set_experience_date(e, "start_date", value),
        ),
        ColumnDef(
            "Fin", width=110,
            value=lambda e: e.end_date or "Présent",
            has_value=lambda e: bool(e.end_date),
            edit_value=lambda e, value: _set_experience_date(e, "end_date", value),
        ),
        ColumnDef(
            "Durée", width=100,
            value=lambda e: calculate_duration(e.start_date, e.end_date),
            has_value=lambda e: bool(e.start_date),
        ),
        ColumnDef(
            "Description", width=200,
            value=lambda e: e.description or "",
            has_value=lambda e: bool(e.description),
            edit_value=lambda e, value: replace(e, description=value.strip()),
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
