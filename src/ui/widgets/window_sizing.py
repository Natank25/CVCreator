from PyQt6.QtWidgets import QApplication, QWidget


def set_default_window_size(
    window: QWidget,
    width: int,
    height: int,
    minimum_width: int,
    minimum_height: int,
) -> None:
    """Set a larger default size while keeping the window within the available screen."""
    screen = window.screen() or QApplication.primaryScreen()
    if screen is not None:
        available = screen.availableGeometry()
        max_width = max(1, int(available.width() * 0.95))
        max_height = max(1, int(available.height() * 0.95))
    else:
        max_width = width
        max_height = height

    target_width = min(width, max_width)
    target_height = min(height, max_height)
    window.setMinimumSize(min(minimum_width, target_width), min(minimum_height, target_height))
    window.resize(target_width, target_height)