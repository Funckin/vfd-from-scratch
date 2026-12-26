"""Starts the VFD Explorer. Run with: python vfd_app.py"""

import sys

try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QColor, QPalette
    from PyQt6.QtWidgets import QApplication
except ImportError:
    sys.exit(f"PyQt6 is missing for this Python. Install it with:\n"
             f'    "{sys.executable}" -m pip install PyQt6')

from app.main_window import MainWindow
from app.shared import theme


def dark_palette():
    """Colours for the parts that the style sheet does not reach, such as dialogs."""
    role = QPalette.ColorRole
    palette = QPalette()
    for name, color in [(role.Window, theme.BACKGROUND), (role.Base, theme.CARD), (role.AlternateBase, theme.CONTROL),
                        (role.Button, theme.CONTROL), (role.WindowText, theme.TEXT), (role.Text, theme.TEXT),
                        (role.ButtonText, theme.TEXT), (role.PlaceholderText, theme.MUTED),
                        (role.ToolTipBase, theme.CONTROL), (role.ToolTipText, theme.TEXT),
                        (role.Highlight, theme.BUTTON), (role.HighlightedText, "#ffffff")]:
        palette.setColor(name, QColor(color))
    return palette


def create_window():
    app = QApplication(sys.argv)
    app.setApplicationName("VFD Explorer")
    app.setStyle("Fusion")      # the same starting point on every computer
    if hasattr(app.styleHints(), "setColorScheme"):     # Qt 6.8 and later: dark title bar
        app.styleHints().setColorScheme(Qt.ColorScheme.Dark)
    app.setPalette(dark_palette())
    return app, MainWindow()


def main():
    app, window = create_window()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
