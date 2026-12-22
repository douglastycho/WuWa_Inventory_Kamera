"""Non-blocking startup. Only the controller on the GUI thread touches Qt."""

import logging
from queue import Empty, SimpleQueue
from threading import Event, Thread

from PySide6.QtCore import QObject, QTimer, Signal

from properties.catalogs import install_catalogs
from properties.storage import ROOT
from updater.assetsUpdater import update_assets
from updater.databaseUpdater import discover_languages, update_data

logger = logging.getLogger(__name__)


def refresh(language, stop, events):
    """A daemon owns no widgets or Qt signals and cannot keep the app alive."""
    failures = []
    try:
        try:
            catalogs = update_data(language, stop)
            if not stop.is_set():
                events.put(("catalogs", catalogs))
            if not stop.is_set() and not (ROOT / "data/languages.json").is_file():
                try:
                    discover_languages(stop, ROOT / "data")
                except Exception:
                    logger.exception("Cannot discover additional game languages")
                    failures.append("languages")
        except Exception:
            logger.exception("Game data update failed. Keeping local catalogs.")
            failures.append("game data")
        if not stop.is_set():
            try:
                update_assets(stop)
            except Exception:
                logger.exception("Icon update failed. Keeping local icons.")
                failures.append("icons")
    finally:
        events.put(("done", "Could not update " + " and ".join(failures) + "." if failures else ""))


class StartupUpdates(QObject):
    catalogsChanged = Signal()
    finished = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.stop = Event()
        self.events = SimpleQueue()
        self.poll = QTimer(self)
        self.poll.timeout.connect(self.drain)
        self.deadline = QTimer(self)
        self.deadline.setSingleShot(True)
        self.deadline.timeout.connect(self.timeout)
        self.started = False

    def start(self, enabled, language):
        if self.started or self.stop.is_set():
            return
        self.started = True
        if not enabled:
            self.finish("Startup updates are disabled.")
            return
        try:
            Thread(target=refresh, args=(language, self.stop, self.events), daemon=True).start()
            self.poll.start(100)
            self.deadline.start(120_000)
        except Exception:
            logger.exception("Cannot start update worker")
            self.finish("Updates unavailable. Using local files.")

    def drain(self):
        while not self.stop.is_set():
            try:
                kind, value = self.events.get_nowait()
            except Empty:
                return
            if kind == "catalogs":
                try:
                    install_catalogs(value)
                except Exception:
                    logger.exception("Cannot activate refreshed catalogs")
                    self.finish("Unable to load updated catalogs.")
                    return
                self.catalogsChanged.emit()
            else:
                self.finish(value)

    def timeout(self):
        logger.warning("Startup update deadline exceeded")
        self.finish("Updates timed out. Using local files.")

    def finish(self, message):
        if self.stop.is_set():
            return
        self.stop.set()
        self.poll.stop()
        self.deadline.stop()
        self.finished.emit(message)

    def shutdown(self):
        self.finish("Updates cancelled.")
