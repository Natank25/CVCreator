from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QFormLayout, QLabel, QWidget


def style_form_labels(form_layout: QFormLayout, reference: QWidget) -> None:
    """Give a form's row labels the shared look and align them with the first line of their field.

    ``reference`` is a single-line field of the form (e.g. a QLineEdit) whose height sets the
    label height, so labels of tall fields (text areas, tables) line up with their top line.
    Trailing colons are dropped: the label column already separates labels from fields.
    """
    reference.ensurePolished()
    line_height = reference.sizeHint().height()
    for row in range(form_layout.rowCount()):
        item = form_layout.itemAt(row, QFormLayout.ItemRole.LabelRole)
        label = item.widget() if item is not None else None
        if isinstance(label, QLabel):
            label.setObjectName("form_label")
            label.setText(label.text().rstrip().rstrip(":").rstrip())
            # Pad rather than fix the height: a fixed-height label stops QFormLayout
            # from growing tall fields and spreads the spare space between rows instead.
            label.ensurePolished()
            top = max(0, (line_height - label.sizeHint().height()) // 2)
            label.setContentsMargins(0, top, 0, 0)
            label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
