"""Isolated widget tests. Never call app.start(), show(), or the scanner."""

import json
import sys
from threading import Event, current_thread
from unittest.mock import Mock

import pytest

from properties import catalogs, storage


@pytest.fixture(scope="module")
def qt(tmp_path_factory):
    root = tmp_path_factory.mktemp("isolated")
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("QT_QPA_PLATFORM", "offscreen")
        patch.setattr(storage, "ROOT", root)
        patch.setattr(catalogs, "ROOT", root)
        patch.chdir(root)
        from PySide6.QtWidgets import QApplication

        application = QApplication.instance() or QApplication([])
        assert application.platformName() == "offscreen"
        assert not (root / "config/config.json").exists()
        import app
        import ui.mainUI
        from ui import loadingUI

        patch.setattr(loadingUI, "discover_languages", Mock())
        patch.setattr(ui.mainUI, "isUserAdmin", lambda: False)
        patch.setattr(loadingUI, "update_assets", Mock(side_effect=AssertionError("No network")))
        patch.setattr(loadingUI, "update_data", Mock(side_effect=AssertionError("No network")))
        yield application, app, loadingUI


@pytest.fixture
def window(qt, monkeypatch):
    application, app, _ = qt
    monkeypatch.setattr(app.cfg.checkUpdateAtStartUp, 'value', False)
    widget = app.create_window(application)
    yield widget
    widget.close()
    widget.deleteLater()
    application.processEvents()


def test_offline_window_without_catalogs_or_icons(qt, window):
    _, app, loading = qt
    assert not app.cfg.get(app.cfg.checkUpdateAtStartUp)
    panel = window.homeInterface.lControlPanel
    assert not panel.startScanning.isEnabled()
    assert panel.openExportFolder.isEnabled()
    assert "Icons unavailable" in panel.status.text()
    assert "catalogs" in panel.status.text()
    assert "disabled" in panel.status.text()
    assert not window.isVisible()
    assert "rapidocr_onnxruntime" not in sys.modules
    loading.update_data.assert_not_called()
    loading.update_assets.assert_not_called()


def test_worker_exception_finishes_once_off_gui_thread(qt, monkeypatch):
    _, _, loading = qt
    completed = Event()
    threads = []

    def fail(*args):
        threads.append(current_thread())
        raise RuntimeError("provider failed")

    monkeypatch.setattr(loading, "update_data", fail)
    monkeypatch.setattr(loading, "update_assets", fail)
    controller = loading.StartupUpdates()
    results = []
    controller.finished.connect(results.append)
    original = loading.refresh

    def wrapped(*args):
        original(*args)
        completed.set()

    monkeypatch.setattr(loading, "refresh", wrapped)
    controller.start(True, "en")
    assert completed.wait(3)
    controller.drain()
    controller.drain()
    controller.shutdown()
    assert results == ["Could not update game data and icons."]
    assert len(threads) == 2 and current_thread() not in threads
    assert not controller.poll.isActive() and not controller.deadline.isActive()


@pytest.mark.parametrize("action", ["shutdown", "timeout"])
def test_late_completion_is_ignored(qt, action, monkeypatch):
    _, _, loading = qt
    monkeypatch.setattr(loading, "Thread", Mock())
    controller = loading.StartupUpdates()
    results = []
    controller.finished.connect(results.append)
    controller.start(True, "en")
    getattr(controller, action)()
    controller.events.put(("done", "late"))
    controller.drain()
    controller.shutdown()
    assert len(results) == 1 and results[0] != "late"
    assert controller.stop.is_set()


def test_unknown_ids_survive_edit_and_invalid_load(window, tmp_path, monkeypatch):
    from ui.inventoryUI import QFileDialog

    path = tmp_path / "items.json"
    path.write_text('{"42":7,"19":0}', encoding="utf-8")
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *args: (str(path), ""))
    view = window.inventoryInterface
    buttons = view.inventoryFileCard
    assert not buttons.buttons[1].isEnabled()
    buttons.buttonClicked.emit(0)
    assert buttons.buttons[1].isEnabled()
    field = view.gridLayout.itemAt(0).widget().quantityLineEdit
    field.setText("")
    buttons.buttonClicked.emit(1)
    assert json.loads(path.read_text()) == {"42": 7, "19": 0}
    field.setText("9")
    buttons.buttonClicked.emit(1)
    assert json.loads(path.read_text()) == {"42": 9, "19": 0}
    path.write_text('{"42":2,"42":3}', encoding="utf-8")
    buttons.buttonClicked.emit(0)
    buttons.buttonClicked.emit(1)
    assert not buttons.buttons[1].isEnabled()
    assert path.read_text() == '{"42":2,"42":3}'


def test_first_launch_offline_returns_before_providers_finish(qt, monkeypatch):
    application, app, loading = qt
    assert app.cfg.get(app.cfg.checkUpdateAtStartUp)
    entered, release, done = Event(), Event(), Event()

    def offline(*args):
        entered.set()
        release.wait(3)
        raise TimeoutError("offline")

    worker = loading.refresh

    def run(*args):
        worker(*args)
        done.set()

    monkeypatch.setattr(loading, "refresh", run)
    monkeypatch.setattr(loading, "update_data", offline)
    monkeypatch.setattr(loading, "update_assets", Mock(side_effect=TimeoutError))
    widget = app.create_window(application)
    try:
        controller = widget.findChild(loading.StartupUpdates)
        assert entered.wait(3)
        assert controller.poll.isActive()
        assert widget.settingInterface.isEnabled()
        assert widget.inventoryInterface.isEnabled()
        release.set()
        assert done.wait(3)
        controller.drain()
        assert "Could not update" in widget.homeInterface.lControlPanel.status.text()
        assert not controller.deadline.isActive()
    finally:
        release.set()
        widget.close()
        widget.deleteLater()
        application.processEvents()


def test_worker_creation_failure_finishes_once(qt, monkeypatch):
    _, _, loading = qt
    monkeypatch.setattr(loading, "Thread", Mock(side_effect=RuntimeError("no thread")))
    controller = loading.StartupUpdates()
    messages = []
    controller.finished.connect(messages.append)
    controller.start(True, "en")
    controller.start(True, "en")
    assert messages == ["Updates unavailable. Using local files."]


def test_missing_catalog_blocks_scan_before_ocr(qt, monkeypatch):
    from scraping import scraperExectuter as executor

    monkeypatch.setattr(executor, "isUserAdmin", lambda: True)
    factory = Mock(side_effect=AssertionError("must not initialize"))
    monkeypatch.setattr(executor, "get_engine", factory)
    assert executor.startScraper(["characters"])[0] == "warning"
    factory.assert_not_called()


def test_export_rejects_duplicate_serialized_ids(qt, tmp_path, monkeypatch):
    from scraping.utils import common

    monkeypatch.setattr(common.cfg.exportFolder, "value", str(tmp_path))
    name = "inventory_wuwainventorykamera.json"
    common.savingScraped({name: ({2: 9}, dict)})
    with pytest.raises(ValueError):
        common.savingScraped({name: ({2: 4, "2": 6}, dict)})
    common.savingScraped({name: ({}, dict)})
    assert json.loads((tmp_path / name).read_text()) == {"2": 9}


def test_cache_refresh_enables_only_ready_scanners(qt, window, monkeypatch):
    _, _, loading = qt
    panel = window.homeInterface.lControlPanel
    monkeypatch.setattr(loading, "Thread", Mock())
    controller = loading.StartupUpdates()
    controller.catalogsChanged.connect(panel.refreshAvailability)
    controller.start(True, "en")
    old_items = catalogs.CATALOGS["items"].copy()
    old_labels = catalogs.CATALOGS["definedText"].copy()
    try:
        data = {"items": {"token": {"id": 17, "name": "Token"}},
                "definedText": {catalogs.TERMINAL: "terminal"}}
        controller.events.put(("catalogs", data))
        controller.events.put(("done", ""))
        controller.drain()
        assert panel.scanDevItems.isEnabled() and panel.scanResources.isEnabled()
        assert panel.startScanning.isEnabled()
        assert not panel.scanAchievements.isEnabled()
        assert not panel.scanCharacters.isEnabled()
        assert not panel.scanWeapons.isEnabled()
        assert not panel.scanEchoes.isEnabled()
    finally:
        for name, previous in (("items", old_items), ("definedText", old_labels)):
            catalogs.CATALOGS[name].clear()
            catalogs.CATALOGS[name].update(previous)


def test_unavailable_ocr_is_reported_before_scanner_import(qt, monkeypatch):
    from scraping import scraperExectuter as executor

    monkeypatch.setattr(executor, "isUserAdmin", lambda: True)
    monkeypatch.setattr(executor, "available", lambda key: True)
    monkeypatch.setattr(executor, "get_engine", Mock(side_effect=executor.OCRUnavailable("missing")))
    assert executor.startScraper(["characters"]) == ("error", "OCR unavailable", "missing")


def test_saved_preference_and_corrupt_languages(qt, monkeypatch, tmp_path):
    import runpy
    from pathlib import Path

    monkeypatch.setattr(storage, "ROOT", tmp_path)
    storage.save_json(tmp_path / "data/languages.json", ["wrong schema"])
    path = tmp_path / "config/config.json"
    storage.save_json(path, {"Update": {"CheckUpdateAtStartUp": False}})
    # Use an isolated QConfig loader without replacing the application's singleton.
    import qfluentwidgets

    monkeypatch.setattr(qfluentwidgets, "qconfig", qfluentwidgets.QConfig())
    module = runpy.run_path(str(Path(storage.__file__).with_name("config.py")))
    assert module["LANGUAGES"] == {"English": "en"}
    assert module["cfg"].checkUpdateAtStartUp.value is False
    assert module["cfg"].file == path
    assert "rapidocr_onnxruntime" not in sys.modules
