from __future__ import annotations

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
from src.utils.dates import format_date_display
from src.cli.options import PERSONAL_FILE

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
        ),
        ColumnDef(
            "Établissement", width=180,
            value=lambda e: e.institution,
            has_value=lambda e: bool(e.institution),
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
            "Description", width=200,
            value=lambda e: (e.description or "")[:50] + ("..." if len(e.description or "") > 50 else ""),
            has_value=lambda e: bool(e.description),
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
