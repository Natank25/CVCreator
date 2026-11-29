import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication, QWidget

from src.ui.widgets.window_sizing import set_default_window_size


class WindowSizingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_default_size_is_increased_and_capped_to_available_screen(self) -> None:
        window = QWidget()
        screen = QApplication.primaryScreen()
        available = screen.availableGeometry()
        expected_width = min(1440, int(available.width() * 0.95))
        expected_height = min(900, int(available.height() * 0.95))

        set_default_window_size(window, 1440, 900, 1100, 700)

        self.assertEqual(window.width(), expected_width)
        self.assertEqual(window.height(), expected_height)
        self.assertEqual(window.minimumWidth(), min(1100, expected_width))
        self.assertEqual(window.minimumHeight(), min(700, expected_height))


if __name__ == "__main__":
    unittest.main()