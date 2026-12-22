import sys

from PySide6.QtWidgets import QApplication

from properties.catalogs import install_catalogs, read_catalogs
from properties.config import LANGUAGES, cfg
from ui.loadingUI import StartupUpdates
from ui.mainUI import WuWaInventoryKamera


def create_window(app):
    install_catalogs(read_catalogs())
    window = WuWaInventoryKamera()
    panel = window.homeInterface.lControlPanel
    updates = StartupUpdates(window)
    app.aboutToQuit.connect(updates.shutdown)
    updates.catalogsChanged.connect(panel.refreshAvailability)
    updates.finished.connect(panel.refreshAvailability)
    updates.start(cfg.get(cfg.checkUpdateAtStartUp), LANGUAGES[cfg.get(cfg.gameLanguage)])
    return window


def start():
    app = QApplication(sys.argv)
    window = create_window(app)
    window.show()
    app.exec()
