"""Doors Digitação: curso de digitação todo em português (Python + Qt 6)."""

import sys


def main():
    from PyQt6.QtGui import QIcon
    from PyQt6.QtWidgets import QApplication

    from .ui.janela import App, Janela

    QApplication.setDesktopFileName("org.doors.Digitacao")
    qapp = QApplication(sys.argv)
    qapp.setApplicationName("doors-digitacao")
    qapp.setApplicationDisplayName("Doors Digitação")
    if not QIcon.themeName():
        QIcon.setThemeName("breeze")
    app = App()
    janela = Janela(app)
    janela.show()
    app.sons.musica("calma")
    return qapp.exec()


if __name__ == "__main__":
    sys.exit(main())
