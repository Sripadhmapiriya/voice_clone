"""Entry point for Freelance Factory - Tamil Voice Studio (Windows Desktop)."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from app.ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Freelance Factory - Tamil Voice Studio")
    app.setOrganizationName("FreelanceFactory")

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
