from __future__ import annotations

import os
from pathlib import Path

"""Global application stylesheet for CVCreator."""

_CHECKMARK_SVG = Path(os.path.dirname(__file__)) / "resources" / "checkmark.svg"
_CHEVRON_SVG = Path(os.path.dirname(__file__)) / "resources" / "chevron-down.svg"

DARK_THEME_TEMPLATE = """
/* ============================================================
   CVCreator Dark Theme — Modern, clean, professional look
   ============================================================ */

/* --- Main Window --- */
QMainWindow {
    background-color: #1e1e2e;
}

/* --- Sidebar --- */
QWidget#sidebar {
    background-color: #181825;
    border-right: 1px solid #313244;
}

/* --- Navigation Buttons --- */
QWidget#sidebar QPushButton {
    background-color: transparent;
    border: none;
    border-left: 3px solid transparent;
    color: #a6adc8;
    padding: 8px 12px;
    padding-left: 13px;
    font-size: 13px;
    border-radius: 6px;
    text-align: left;
    min-height: 0px;
}

QWidget#sidebar QPushButton:hover {
    background-color: #313244;
    color: #cdd6f4;
}

QWidget#sidebar QPushButton:checked {
    background-color: #2a2d43;
    border-left: 3px solid #89b4fa;
    color: #89b4fa;
    font-weight: bold;
}

QLabel#sidebar_title {
    background-color: transparent;
    color: #cdd6f4;
    font-size: 18px;
    font-weight: bold;
    padding: 6px 4px 2px 4px;
}

QLabel#sidebar_subtitle {
    background-color: transparent;
    color: #6c7086;
    font-size: 11px;
    padding: 0 4px 0 4px;
}

QLabel#sidebar_section {
    background-color: transparent;
    color: #6c7086;
    font-size: 10px;
    font-weight: bold;
    letter-spacing: 1px;
    padding: 12px 4px 4px 4px;
}

/* --- Stacked Widget (content area) --- */
QStackedWidget {
    background-color: #1e1e2e;
}

/* --- Screens (QWidget containers) --- */
QWidget {
    background-color: #1e1e2e;
    color: #cdd6f4;
    font-size: 13px;
}

/* --- Toolbars --- */
QHBoxLayout {
    spacing: 8px;
}

/* --- Buttons --- */
QPushButton {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 8px 16px;
    font-size: 13px;
    min-height: 28px;
}

QPushButton#compact {
    padding: 6px 6px;
    font-size: 12px;
}

QPushButton:hover {
    background-color: #45475a;
    border-color: #585b70;
}

QPushButton:pressed {
    background-color: #585b70;
}

QPushButton:disabled {
    background-color: #24253a;
    color: #6c7086;
    border-color: #313244;
}

/* --- Primary/Action Buttons (Generate, Save) --- */
QPushButton#primary {
    background-color: #89b4fa;
    color: #1e1e2e;
    border: none;
    font-weight: bold;
    padding: 8px 20px;
}

QPushButton#primary:hover {
    background-color: #74c7ec;
}

QPushButton#primary:pressed {
    background-color: #89dceb;
}

QPushButton#primary:disabled {
    background-color: #313244;
    color: #6c7086;
    border: none;
}

/* --- Secondary Buttons (Edit, etc.) --- */
QPushButton#secondary {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 8px 16px;
    font-size: 13px;
    font-weight: bold;
}

QPushButton#secondary:hover {
    background-color: #45475a;
    border-color: #89b4fa;
}

QPushButton#secondary:pressed {
    background-color: #585b70;
}

QPushButton#secondary:disabled {
    background-color: #24253a;
    color: #6c7086;
    border-color: #313244;
}

/* --- Danger Buttons (Delete) --- */
QPushButton#danger {
    background-color: transparent;
    color: #f38ba8;
    border: 1px solid #f38ba8;
    font-weight: bold;
}

QPushButton#danger:hover {
    background-color: #f38ba8;
    color: #1e1e2e;
}

QPushButton#danger:pressed {
    background-color: #eba0ac;
    color: #1e1e2e;
}

QPushButton#danger:disabled {
    background-color: transparent;
    color: #6c7086;
    border: 1px solid #313244;
}

/* --- Tables --- */
QTableWidget {
    background-color: #1e1e2e;
    color: #cdd6f4;
    border: 1px solid #313244;
    border-radius: 8px;
    gridline-color: #313244;
    selection-background-color: #89b4fa;
    selection-color: #1e1e2e;
    alternate-background-color: #181825;
}

QTableWidget::item {
    padding: 4px 10px;
    border: none;
    border-bottom: 1px solid #2a2b3d;
}

QTableWidget::item:selected {
    background-color: #89b4fa;
    color: #1e1e2e;
}

/* --- Scroll Areas --- */
QScrollArea {
    border: none;
    background-color: transparent;
}

/* --- Scrollbars --- */
QScrollBar:vertical {
    background-color: #181825;
    width: 10px;
    border-radius: 5px;
}

QScrollBar::handle:vertical {
    background-color: #45475a;
    border-radius: 5px;
    min-height: 20px;
}

QScrollBar::handle:vertical:hover {
    background-color: #585b70;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar:horizontal {
    background-color: #181825;
    height: 10px;
    border-radius: 5px;
}

QScrollBar::handle:horizontal {
    background-color: #45475a;
    border-radius: 5px;
    min-width: 20px;
}

QScrollBar::handle:horizontal:hover {
    background-color: #585b70;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}

/* --- Line Edits --- */
QLineEdit {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 13px;
    selection-background-color: #89b4fa;
    selection-color: #1e1e2e;
}

QLineEdit:hover {
    border-color: #585b70;
}

QLineEdit:focus {
    border-color: #89b4fa;
    border-width: 2px;
    padding: 7px 11px;
}

QLineEdit:disabled {
    background-color: #181825;
    color: #585b70;
}

/* --- Text Edits --- */
QTextEdit {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 13px;
    selection-background-color: #89b4fa;
    selection-color: #1e1e2e;
}

QTextEdit:hover {
    border-color: #585b70;
}

QTextEdit:focus {
    border-color: #89b4fa;
    border-width: 2px;
    padding: 7px 11px;
}

/* --- Labels --- */
QLabel {
    color: #cdd6f4;
    font-size: 13px;
}

QLabel#section_title {
    color: #cdd6f4;
    font-size: 22px;
    font-weight: bold;
    padding: 0;
}

QLabel#section_hint {
    color: #7f849c;
    font-size: 12px;
}

/* --- Card panels --- */
QFrame#card {
    background-color: #181825;
    border: 1px solid #313244;
    border-radius: 10px;
}

QFrame#card QLabel, QFrame#card QCheckBox {
    background-color: transparent;
}

QLabel#card_title {
    color: #a6adc8;
    font-size: 11px;
    font-weight: bold;
    letter-spacing: 1px;
}

QFrame#card QScrollArea, QFrame#card QScrollArea > QWidget > QWidget {
    background-color: transparent;
}

QFrame#card_separator {
    background-color: #313244;
    border: none;
    max-height: 1px;
    min-height: 1px;
}

/* --- CV preview area --- */
QScrollArea#preview_scroll, QScrollArea#preview_scroll > QWidget > QWidget {
    background-color: #11111b;
    border-radius: 10px;
}

QLabel#preview_message {
    background-color: transparent;
    color: #7f849c;
    font-size: 15px;
    padding: 48px;
}

QLabel#preview_error {
    background-color: transparent;
    color: #f38ba8;
    font-size: 15px;
    padding: 48px;
}

/* --- Tooltips --- */
QToolTip {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 4px;
    padding: 4px 8px;
}

/* --- Combo Boxes --- */
QComboBox {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 13px;
    min-height: 22px;
}

QComboBox:hover {
    border-color: #585b70;
}

QComboBox:focus {
    border-color: #89b4fa;
}

QComboBox::drop-down {
    border: none;
    width: 28px;
    subcontrol-origin: padding;
    subcontrol-position: center right;
}

QComboBox::down-arrow {
    image: url({CHEVRON_PATH});
    width: 12px;
    height: 12px;
}

QComboBox QAbstractItemView {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    selection-background-color: #89b4fa;
    selection-color: #1e1e2e;
    outline: none;
}

QComboBox QAbstractItemView::item {
    padding: 8px 12px;
}

QComboBox QAbstractItemView::item:selected {
    background-color: #89b4fa;
    color: #1e1e2e;
}

/* --- Splitter --- */
QSplitter::handle {
    background-color: #313244;
}

QSplitter::handle:horizontal {
    width: 1px;
}

/* --- Preview text area (light background for CV preview) --- */
QTextEdit#previewText {
    background-color: #1e1e2e;
    color: #cdd6f4;
    border: none;
    font-size: 14px;
    padding: 16px;
}

/* --- Section subtitle --- */
QLabel#section_subtitle {
    color: #a6adc8;
    font-size: 14px;
}

QLabel#form_label {
    color: #a6adc8;
    font-weight: bold;
}

/* --- Tag chip buttons --- */
QPushButton[tagChip="true"] {
    background-color: #89b4fa;
    color: #1e1e2e;
    border: none;
    border-radius: 4px;
    font-size: 10px;
    font-weight: bold;
    padding: 2px 8px;
}

QPushButton[tagChip="true"]:hover {
    background-color: #74c7ec;
}

/* --- Checkboxes --- */
QCheckBox {
    color: #cdd6f4;
    font-size: 13px;
    spacing: 10px;
    padding: 4px 4px;
}

QCheckBox::indicator {
    width: 20px;
    height: 20px;
    border-radius: 5px;
    border: 2px solid #585b70;
    background-color: #313244;
}

QCheckBox::indicator:hover {
    border-color: #89b4fa;
    background-color: #45475a;
}

QCheckBox::indicator:checked {
    background-color: #a6e3a1;
    border-color: #a6e3a1;
    image: url({CHECKMARK_PATH});
}

QCheckBox::indicator:unchecked:hover {
    border-color: #89b4fa;
    background-color: #45475a;
}

QCheckBox::indicator:disabled {
    border-color: #45475a;
    background-color: #313244;
}

QCheckBox::indicator:checked:disabled {
    background-color: #585b70;
    border-color: #585b70;
}

/* --- Radio Buttons --- */
QRadioButton {
    color: #cdd6f4;
    font-size: 13px;
    spacing: 8px;
}

QRadioButton::indicator {
    width: 18px;
    height: 18px;
    border-radius: 9px;
    border: 2px solid #45475a;
    background-color: #313244;
}

QRadioButton::indicator:hover {
    border-color: #89b4fa;
}

QRadioButton::indicator:checked {
    background-color: #89b4fa;
    border-color: #89b4fa;
}

/* --- Dialogs --- */
QDialog {
    background-color: #1e1e2e;
    color: #cdd6f4;
}

QDialog QLabel {
    color: #cdd6f4;
}

/* --- Message Boxes --- */
QMessageBox {
    background-color: #1e1e2e;
}

QMessageBox QLabel {
    color: #cdd6f4;
}

QMessageBox QPushButton {
    min-width: 80px;
}

/* --- Form Layout --- */
QFormLayout {
    spacing: 12px;
}

/* --- Input Dialog --- */
QInputDialog {
    background-color: #1e1e2e;
}

/* --- File Dialog --- */
QFileDialog {
    background-color: #1e1e2e;
    color: #cdd6f4;
}

QFileDialog QLabel {
    color: #cdd6f4;
}

QFileDialog QPushButton {
    min-width: 80px;
}

/* --- Tag Input Container --- */
QWidget#tagInput {
    background-color: #313244;
    border: 1px solid #45475a;
    border-radius: 6px;
}

QWidget#tagInput:hover {
    border-color: #585b70;
}

/* --- Tabs --- */
QTabWidget::pane {
    background-color: #181825;
    border: 1px solid #313244;
    border-radius: 8px;
    top: -1px;
    padding: 4px;
}

QTabBar::tab {
    background-color: transparent;
    color: #a6adc8;
    border: none;
    border-bottom: 2px solid transparent;
    padding: 8px 14px;
    margin-right: 2px;
}

QTabBar::tab:hover {
    color: #cdd6f4;
}

QTabBar::tab:selected {
    color: #89b4fa;
    border-bottom: 2px solid #89b4fa;
    font-weight: bold;
}

/* --- Lists and trees --- */
QListWidget, QTreeWidget, QPlainTextEdit {
    background-color: #181825;
    color: #cdd6f4;
    border: none;
    outline: none;
}

QPlainTextEdit {
    background-color: #313244;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 6px;
}

QListWidget::item, QTreeWidget::item {
    padding: 5px 4px;
    border-radius: 4px;
}

QListWidget::item:hover, QTreeWidget::item:hover {
    background-color: #313244;
}

QListWidget::item:selected, QTreeWidget::item:selected {
    background-color: #45475a;
    color: #cdd6f4;
}

QListWidget::indicator, QTreeWidget::indicator {
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 2px solid #585b70;
    background-color: #313244;
}

QListWidget::indicator:checked, QTreeWidget::indicator:checked {
    background-color: #a6e3a1;
    border-color: #a6e3a1;
    image: url({CHECKMARK_PATH});
}

QTreeWidget::indicator:indeterminate {
    background-color: #89b4fa;
    border-color: #89b4fa;
}

/* --- Tag Chip (pill) --- */
QWidget#tag_chip {
    background-color: transparent;
    border: none;
    min-height: 28px;
    max-height: 28px;
}

/* --- Tag Chip Label --- */
QLabel#tag_chip_label {
    background-color: transparent;
    color: #1e1e2e;
    font-size: 12px;
    font-weight: 600;
    padding: 2px 4px;
}

/* --- Tag Chip Close Button --- */
QPushButton#tag_chip_close {
    background-color: transparent;
    color: #1e1e2e;
    border: none;
    border-radius: 10px;
    font-size: 16px;
    font-weight: bold;
    padding: 0;
    min-width: 20px;
    min-height: 20px;
    max-width: 20px;
    max-height: 20px;
}

QPushButton#tag_chip_close:hover {
    background-color: rgba(235, 160, 172, 0.8);
    color: #1e1e2e;
}

QPushButton#tag_chip_close:pressed {
    background-color: #eba0ac;
}

/* --- Tag Input Line Edit --- */
QLineEdit#tag_input {
    background-color: transparent;
    border: none;
    padding: 6px 8px;
    font-size: 13px;
    color: #cdd6f4;
}

QLineEdit#tag_input:focus {
    border: none;
    padding: 6px 8px;
}

QLineEdit#tag_input::placeholder {
    color: #585b70;
    font-style: italic;
}

/* --- Status/Progress Labels --- */
QLabel#status {
    color: #a6e3a1;
    font-size: 12px;
    font-style: italic;
    padding: 4px;
}

/* --- Empty State Labels --- */
QLabel#empty_state {
    background-color: transparent;
    color: #7f849c;
    font-size: 14px;
    padding: 40px;
}

/* --- Config Cards (legacy, kept for backward compatibility) --- */
QPushButton#config_card {
    background-color: #313244;
    border: 1px solid #45475a;
    border-radius: 8px;
    padding: 12px 16px;
    text-align: left;
    min-height: 40px;
    font-size: 13px;
}

QPushButton#config_card:hover {
    background-color: #45475a;
    border-color: #89b4fa;
}

/* --- Configs Table --- */
QTableWidget#configs_table {
    background-color: #1e1e2e;
    border: 1px solid #45475a;
    border-radius: 8px;
    gridline-color: transparent;
    selection-background-color: #45475a;
    selection-color: #cdd6f4;
    alternate-background-color: #181825;
    font-size: 13px;
}

QTableWidget#configs_table::item {
    padding: 4px 10px;
    border: none;
}

QTableWidget#configs_table::item:selected {
    background-color: #45475a;
    color: #cdd6f4;
}

QHeaderView::section {
    background-color: #313244;
    color: #a6adc8;
    border: none;
    border-bottom: 1px solid #45475a;
    padding: 8px 13px;
    font-size: 11px;
    font-weight: bold;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}

QTableCornerButton::section {
    background-color: #313244;
    border: none;
}

QHeaderView::section:first {
    border-top-left-radius: 8px;
}

QHeaderView::section:last {
    border-top-right-radius: 8px;
}

QHeaderView::section:hover {
    background-color: #45475a;
    color: #cdd6f4;
}

/* --- Configs Status Label --- */
QLabel#configs_status {
    color: #585b70;
    font-size: 12px;
    font-style: italic;
    padding: 4px 0;
}

"""

LIGHT_ACCENT = "#89b4fa"
DARK_BG = "#1e1e2e"
SIDEBAR_BG = "#181825"
SURFACE_BG = "#313244"
BORDER_COLOR = "#45475a"
TEXT_PRIMARY = "#cdd6f4"
TEXT_SECONDARY = "#a6adc8"
TEXT_MUTED = "#585b70"


def get_dark_theme() -> str:
    """Return the dark theme stylesheet with resource paths resolved."""
    return (
        DARK_THEME_TEMPLATE
        .replace("{CHECKMARK_PATH}", _CHECKMARK_SVG.as_posix())
        .replace("{CHEVRON_PATH}", _CHEVRON_SVG.as_posix())
    )


# Backward-compatible alias
DARK_THEME = get_dark_theme()
