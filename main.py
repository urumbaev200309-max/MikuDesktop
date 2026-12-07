import os, sys
os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")
from PySide6.QtWidgets import QApplication
from miku.ui import MikuApp


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName("MikuDesktop")
    mk = MikuApp()  # noqa: F841 (держим ссылку)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
