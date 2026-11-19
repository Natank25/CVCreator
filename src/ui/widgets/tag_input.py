from __future__ import annotations

from typing import List

from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from PyQt6.QtCore import Qt


class TagInputWidget(QWidget):
    """Custom widget for managing tags with removable chips and autocomplete."""

    def __init__(self, existing_tags: List[str] | None = None, parent=None):
        super().__init__(parent)
        self._existing_tags = existing_tags or []
        self._tags: List[str] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Tag chips container
        self._chips_layout = QHBoxLayout()
        self._chips_layout.setContentsMargins(0, 0, 0, 0)
        self._chips_layout.setSpacing(4)
        layout.addLayout(self._chips_layout)

        # Input line
        input_layout = QHBoxLayout()
        self._input = QLineEdit()
        self._input.setPlaceholderText("Ajouter une étiquette...")
        self._input.returnPressed.connect(self._add_tag_from_input)
        input_layout.addWidget(self._input)
        layout.addLayout(input_layout)

    def _add_tag_from_input(self) -> None:
        """Add a tag from the input field."""
        tag = self._input.text().strip().lower()
        if tag and tag not in self._tags:
            self._tags.append(tag)
            self._render_chips()
            self._input.clear()

    def _remove_tag(self, tag: str) -> None:
        """Remove a tag by clicking its chip."""
        if tag in self._tags:
            self._tags.remove(tag)
            self._render_chips()

    def _render_chips(self) -> None:
        """Render all tags as removable chips."""
        # Clear existing widgets
        for i in reversed(range(self._chips_layout.count())):
            widget = self._chips_layout.itemAt(i).widget()
            if widget is not None:
                widget.deleteLater()

        for tag in self._tags:
            chip = QPushButton(f"{tag} ✕")
            chip.setFixedSize(100, 24)
            chip.setToolTip(f"Cliquer pour supprimer '{tag}'")
            chip.clicked.connect(lambda checked=False, t=tag: self._remove_tag(t))
            self._chips_layout.addWidget(chip)

    def get_tags(self) -> List[str]:
        """Return the current list of tags."""
        # Check if there's remaining text in the input
        remaining = self._input.text().strip().lower()
        if remaining and remaining not in self._tags:
            self._tags.append(remaining)
        return list(self._tags)

    def set_tags(self, tags: List[str]) -> None:
        """Set tags from a list and render chips."""
        self._tags = [t.lower().strip() for t in tags if t.strip()]
        self._render_chips()

    def set_existing_tags(self, tags: List[str]) -> None:
        """Set the list of existing tags for autocomplete reference."""
        self._existing_tags = [t.lower().strip() for t in tags]

    def get_existing_tags(self) -> List[str]:
        """Return all unique tags (current + existing)."""
        all_tags = set(self._tags)
        all_tags.update(self._existing_tags)
        return sorted(all_tags)
