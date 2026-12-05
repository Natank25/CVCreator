from __future__ import annotations

from typing import List

from PyQt6.QtCore import QStringListModel, Qt, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QPainter, QPen
from PyQt6.QtWidgets import (
    QCompleter,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


class _TagChip(QWidget):
    """A small pill-shaped tag chip with a label and a close button."""

    removed = pyqtSignal(str)

    def __init__(self, tag: str, parent=None):
        super().__init__(parent)
        self._tag = tag
        self.setObjectName("tag_chip")
        self.setMouseTracking(True)
        self.setFixedHeight(28)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 2, 6, 2)
        layout.setSpacing(4)

        label = QLabel(tag)
        label.setObjectName("tag_chip_label")
        layout.addWidget(label)

        close = QPushButton("\u00d7")
        close.setObjectName("tag_chip_close")
        close.setFixedSize(20, 20)
        close.setToolTip(f"Supprimer \u00ab {tag} \u00bb")
        close.clicked.connect(self._on_close)
        layout.addWidget(close)

    def paintEvent(self, event) -> None:
        """Paint the chip with rounded corners."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Determine colors based on hover state
        bg_color = QColor("#74c7ec") if self.underMouse() else QColor("#89b4fa")
        border_color = QColor("#89dceb") if self.underMouse() else QColor("#74c7ec")
        
        # Draw rounded rectangle background
        painter.setPen(QPen(border_color, 1))
        painter.setBrush(QBrush(bg_color))
        painter.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), 14, 14)
        painter.end()

    def _on_close(self) -> None:
        self.removed.emit(self._tag)


class TagInputWidget(QWidget):
    """Custom widget for managing tags with removable chips and autocomplete."""

    def __init__(self, existing_tags: List[str] | None = None, parent=None):
        super().__init__(parent)
        self.setObjectName("tagInput")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        self._existing_tags = existing_tags or []
        self._tags: List[str] = []
        self._chip_widgets: List[_TagChip] = []

        # Outer container with border
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        # Chips area - simple QHBoxLayout directly in the main layout
        self._chips_layout = QHBoxLayout()
        self._chips_layout.setContentsMargins(0, 0, 0, 0)
        self._chips_layout.setSpacing(5)
        self._chips_layout.addStretch()
        layout.addLayout(self._chips_layout)

        # Input line with autocomplete
        self._input = QLineEdit()
        self._input.setObjectName("tag_input")
        self._input.setPlaceholderText("Ajouter une étiquette, puis Entr\u00e9e...")
        self._input.returnPressed.connect(self._add_tag_from_input)
        layout.addWidget(self._input)

        # Autocomplete from existing tags
        self._completer = QCompleter()
        self._completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self._completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self._completer.activated.connect(self._on_completer_activated)
        self._input.setCompleter(self._completer)
        self._update_completer()

    def _on_completer_activated(self, text: str) -> None:
        """Handle selecting a tag from the autocomplete dropdown."""
        tag = text.strip().lower()
        if tag and tag not in self._tags:
            self._tags.append(tag)
            self._add_chip(tag)
        self._input.clear()
        self._update_completer()

    def _add_tag_from_input(self) -> None:
        """Add a tag from the input field."""
        tag = self._input.text().strip().lower()
        if tag and tag not in self._tags:
            self._tags.append(tag)
            self._add_chip(tag)
            self._input.clear()
        self._update_completer()

    def _add_chip(self, tag: str) -> None:
        """Create and insert a visual chip for a tag."""
        chip = _TagChip(tag)
        chip.removed.connect(self._on_chip_removed)
        chip.setVisible(True)
        self._chip_widgets.append(chip)
        # Insert before the stretch (last item)
        self._chips_layout.insertWidget(self._chips_layout.count() - 1, chip)

    def _on_chip_removed(self, tag: str) -> None:
        """Handle a chip being closed by the user."""
        if tag in self._tags:
            self._tags.remove(tag)
        for chip in self._chip_widgets:
            if chip._tag == tag:
                chip.hide()
                chip.deleteLater()
                break
        self._chip_widgets = [c for c in self._chip_widgets if c._tag != tag]
        self._update_completer()

    def _remove_tag(self, tag: str) -> None:
        """Remove a tag from the internal list."""
        if tag in self._tags:
            self._tags.remove(tag)

    def _render_chips(self) -> None:
        """Render all tags as removable chips."""
        for chip in self._chip_widgets:
            chip.hide()
            chip.deleteLater()
        self._chip_widgets.clear()

        for tag in self._tags:
            self._add_chip(tag)

    def get_tags(self) -> List[str]:
        """Return the current list of tags."""
        remaining = self._input.text().strip().lower()
        if remaining and remaining not in self._tags:
            self._tags.append(remaining)
        return list(self._tags)

    def set_tags(self, tags: List[str]) -> None:
        """Set tags from a list and render chips."""
        self._tags = [t.lower().strip() for t in tags if t.strip()]
        self._render_chips()
        self._update_completer()

    def _update_completer(self) -> None:
        """Refresh the completer with all known tags, excluding already-selected ones."""
        all_tags = set(self._existing_tags)
        all_tags.update(self._tags)
        # Exclude tags already added as chips
        available = sorted(t for t in all_tags if t not in self._tags)
        model = QStringListModel(available)
        self._completer.setModel(model)

    def set_existing_tags(self, tags: List[str]) -> None:
        """Set the list of existing tags for autocomplete reference."""
        self._existing_tags = [t.lower().strip() for t in tags]
        self._update_completer()

    def get_existing_tags(self) -> List[str]:
        """Return all unique tags (current + existing)."""
        all_tags = set(self._tags)
        all_tags.update(self._existing_tags)
        return sorted(all_tags)
