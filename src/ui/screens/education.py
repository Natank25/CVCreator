from __future__ import annotations

from dataclasses import replace
from typing import List

from src.models.personal import Education
from src.ui.widgets.entity_table import (
    ColumnDef,
    DialogConfig,
    EntityDescriptor,
    EntityTableScreen,
    YamlListStorage,
)
from src.ui.widgets.education_form import EducationFormDialog
from src.cli.options import PERSONAL_FILE
from src.utils.dates import validate_date_format


def _set_education_date(education: Education, field: str, value: str) -> Education:
    value = value.strip()
    if field == "end_date" and value.lower() in ("présent", "present", "—"):
        value = ""
    if value and not validate_date_format(value):
        raise ValueError("Format de date invalide. Utilisez JJ-MM-AAAA ou MM-AAAA.")
    return replace(education, **{field: value})

_education_storage = YamlListStorage(
    yaml_file=PERSONAL_FILE,
    key="education",
    from_dict=Education.from_dict,
)

_BaseEducationScreen = EntityTableScreen(EntityDescriptor(
    title="Formation",
    columns=[
        ColumnDef(
            "Diplôme", width=160,
            value=lambda e: e.degree,
            has_value=lambda e: bool(e.degree),
            edit_value=lambda e, value: replace(e, degree=value.strip()),
        ),
        ColumnDef(
            "Établissement", width=180,
            value=lambda e: e.institution,
            has_value=lambda e: bool(e.institution),
            edit_value=lambda e, value: replace(e, institution=value.strip()),
        ),
        ColumnDef(
            "Début", width=110,
            value=lambda e: e.start_date or "—",
            has_value=lambda e: bool(e.start_date),
            edit_value=lambda e, value: _set_education_date(e, "start_date", value),
        ),
        ColumnDef(
            "Fin", width=110,
            value=lambda e: e.end_date or "Présent",
            has_value=lambda e: bool(e.end_date),
            edit_value=lambda e, value: _set_education_date(e, "end_date", value),
        ),
        ColumnDef(
            "Description", width=200,
            value=lambda e: e.description or "",
            has_value=lambda e: bool(e.description),
            edit_value=lambda e, value: replace(e, description=value.strip()),
        ),
    ],
    storage=_education_storage,
    dialog=DialogConfig(
        dialog_class=EducationFormDialog,
        entity_key="education",
        getter="get_education",
    ),
    delete_message=lambda e: f"Supprimer '{e.degree} à {e.institution}' ?",
))


class EducationScreen(_BaseEducationScreen):
    """Screen for managing education entries."""

    def get_educations(self) -> List[Education]:
        """Return the current list of education entries (backward compat)."""
        return self.get_items()
