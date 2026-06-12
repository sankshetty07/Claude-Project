"""
main.py — Entry point for the Vacation Calendar desktop app.

Run with:
    python main.py
"""

import sys

from PyQt5.QtWidgets import QApplication

from app.main_window import MainWindow


def main() -> None:
    app = QApplication(sys.argv)
    app.setApplicationName("Vacation Calendar")
    app.setStyle("Fusion")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
