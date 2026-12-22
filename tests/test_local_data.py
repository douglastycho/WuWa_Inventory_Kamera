import json
from unittest.mock import Mock

import pytest

from properties import catalogs, ocr, storage


def test_independent_missing_catalogs(tmp_path):
    data = catalogs.read_catalogs(tmp_path)
    data["items"]["test"] = 3
    assert not data["characters"]
    assert not data["weapons"]
    assert data["sonataName"] == []
    assert storage.loadFile(tmp_path / "x") is not storage.loadFile(tmp_path / "x")


@pytest.mark.parametrize("value", [b"{", b"null", b"[]", b"42", b"\xff", b'{"x":{"id":true}}'])
def test_corrupt_or_invalid_catalog(tmp_path, value):
    path = tmp_path / "items.json"
    path.write_bytes(value)
    assert catalogs.read_catalogs(tmp_path)["items"] == {}
    assert path.read_bytes() == value


def test_relative_paths_ignore_working_directory(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "ROOT", tmp_path)
    storage.save_json(tmp_path / "file.json", {"id": "é"})
    assert storage.loadFile("file.json") == {"id": "é"}


def test_partial_catalogs_enable_only_supported_scanners(monkeypatch):
    data = {name: type(value)() for name, value in catalogs.CATALOGS.items()}
    monkeypatch.setattr(catalogs, "CATALOGS", data)
    catalogs.install_catalogs({"items": {"x": {"id": 5, "name": "X"}}})
    assert not catalogs.available("resources")
    catalogs.install_catalogs({"definedText": {catalogs.TERMINAL: "terminal"}})
    assert catalogs.available("resources")
    assert not catalogs.available("weapons")
    catalogs.install_catalogs({"items": {"invalid": 4}})
    assert data["items"]["x"]["id"] == 5


def test_ocr_is_lazy_reused_and_retries_failure(monkeypatch):
    engine = Mock(return_value="text")
    factory = Mock(side_effect=[OSError("missing model"), engine])
    monkeypatch.setattr(ocr, "_engine", None)
    monkeypatch.setattr(ocr, "_create", factory)
    factory.assert_not_called()
    with pytest.raises(ocr.OCRUnavailable):
        ocr.ocr("image")
    assert ocr.ocr("image") == ocr.ocr("another") == "text"
    assert factory.call_count == 2 and engine.call_count == 2


def test_failed_replace_keeps_previous_data(tmp_path, monkeypatch):
    path = tmp_path / "items.json"
    storage.save_json(path, {"old": 1})
    monkeypatch.setattr(type(path), "replace", Mock(side_effect=PermissionError))
    with pytest.raises(PermissionError):
        storage.save_json(path, {"new": 1})
    assert json.loads(path.read_text()) == {"old": 1}
    assert list(tmp_path.iterdir()) == [path]


def test_wrong_container_rejected_before_schema_callback(tmp_path):
    path = tmp_path / "languages.json"
    storage.save_json(path, ["en"])
    assert storage.loadFile(path, validate=lambda data: bool(data.items())) == {}


def test_startup_import_failure_logged_after_configuration(monkeypatch, caplog):
    import sys

    import main

    configure = Mock()
    monkeypatch.setattr(main, "configure_logging", configure)
    # Block the application import itself. No real entry point is invoked.
    monkeypatch.setitem(sys.modules, "app", None)
    with pytest.raises(ModuleNotFoundError):
        main.main()
    configure.assert_called_once()
    assert any(r.levelname == "CRITICAL" and r.exc_info for r in caplog.records)
