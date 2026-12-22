import json
from io import BytesIO
from threading import Event
from unittest.mock import Mock
from urllib.error import HTTPError, URLError

import pytest

from properties.catalogs import ACTIVATED, CLAIM, TERMINAL, read_catalogs
from updater import assetsUpdater as assets
from updater import databaseUpdater as db
from updater import network


@pytest.mark.parametrize("error", [
    TimeoutError(), URLError("offline"), HTTPError("url", 404, "missing", {}, None),
])
def test_network_error_has_timeout_and_keeps_cache(monkeypatch, tmp_path, error):
    request = Mock(side_effect=error)
    monkeypatch.setattr(network, "urlopen", request)
    path = tmp_path / "items.json"
    path.write_bytes(b'{"x":{"id":1,"name":"X"}}')
    with pytest.raises(type(error)):
        db.update_data("en", Event(), tmp_path)
    assert request.call_args.kwargs["timeout"] == network.TIMEOUT > 0
    assert read_catalogs(tmp_path)["items"]["x"]["id"] == 1


def sample():
    labels = {key: value for key, value in db.STATS.items()}
    labels.update({
        TERMINAL: "Terminal", CLAIM: "Claim", ACTIVATED: "Activated",
        "RoleInfo_1_Name": "Hero", "Achievement_2_Name": "First",
        "MonsterInfo_3_Name": "Test", "PhantomFetter_4_Name": "Set",
        "item": "Test Item", "weapon": "Test Weapon",
    })
    return {
        "MultiText.json": labels,
        "ItemInfo.json": [{"Name": "item", "Id": 5}],
        "WeaponConf.json": [{"WeaponName": "weapon", "ModelId": 6, "QualityId": 3}],
    }


def provider(files):
    def respond(url, timeout):
        key = url.split("/")[-1]
        data = files[key]
        content = data if isinstance(data, bytes) else json.dumps(data).encode()
        if url.startswith(network.API):
            content = json.dumps({
                "type": "file", "name": key, "size": len(content),
                "sha": network.blob_id(content),
                "download_url": f"https://raw.githubusercontent.com/example/{key}",
            }).encode()
        return BytesIO(content)

    return respond


@pytest.mark.parametrize("bad", [b"{", [], {"broken": True}, [{"WeaponName": "weapon"}],
    [{"WeaponName": "weapon", "ModelId": 6, "QualityId": 3},
     {"WeaponName": "missing", "ModelId": 9, "QualityId": 4}]])
def test_invalid_last_download_does_not_replace_any_file(monkeypatch, tmp_path, bad):
    files = sample()
    monkeypatch.setattr(network, "urlopen", provider(files))
    db.update_data("en", Event(), tmp_path)
    before = {path: path.read_bytes() for path in tmp_path.iterdir()}
    files["MultiText.json"]["item"] = "New Item"
    files["WeaponConf.json"] = bad
    with pytest.raises((ValueError, KeyError)):
        db.update_data("en", Event(), tmp_path)
    assert before == {path: path.read_bytes() for path in tmp_path.iterdir()}


def test_equal_size_change_and_missing_derived_catalog(monkeypatch, tmp_path):
    files = sample()
    monkeypatch.setattr(network, "urlopen", provider(files))
    db.update_data("en", Event(), tmp_path)
    assert read_catalogs(tmp_path)["items"]["testitem"]["id"] == 5
    files["MultiText.json"]["item"] = "Best Item"
    (tmp_path / "weapons.json").unlink()
    db.update_data("en", Event(), tmp_path)
    result = read_catalogs(tmp_path)
    assert result["items"]["bestitem"]["id"] == 5
    assert result["weapons"]["testweapon"]["rarity"] == 3
    assert result["sonataName"] == ["set"]


def test_icon_listing_cannot_escape_folder_or_replace_existing(monkeypatch, tmp_path):
    cached = tmp_path / "IconA" / "cached.png"
    cached.parent.mkdir()
    cached.write_bytes(b"old")
    monkeypatch.setattr(assets, "FOLDERS", ("IconA",))
    monkeypatch.setattr(assets, "metadata", lambda *_: [
        {"name": "../other.png"}, {"name": "cached.png"}, {"name": "bad.png"}
    ])
    monkeypatch.setattr(assets, "download", lambda *_: b"invalid")
    with pytest.raises(ValueError):
        assets.update_assets(Event(), tmp_path)
    assert cached.read_bytes() == b"old"
    assert not (tmp_path / "other.png").exists()
    assert not (cached.parent / "bad.png").exists()


def test_language_discovery_keeps_english(monkeypatch, tmp_path):
    monkeypatch.setattr(db, "metadata", lambda *_: [{"type": "dir", "name": "en"}])
    db.discover_languages(Event(), tmp_path)
    path = tmp_path / "languages.json"
    assert json.loads(path.read_text()) == {"English": "en"}
    monkeypatch.setattr(db, "metadata", lambda *_: [])
    with pytest.raises(ValueError):
        db.discover_languages(Event(), tmp_path)
    assert json.loads(path.read_text()) == {"English": "en"}


def test_download_integrity_and_cancellation(monkeypatch):
    response = Mock(return_value=BytesIO(b"broken"))
    monkeypatch.setattr(network, "urlopen", response)
    info = {"type": "file", "size": 6, "sha": network.blob_id(b"intact"),
            "download_url": "https://raw.githubusercontent.com/test"}
    with pytest.raises(ValueError):
        network.download(info, Event(), 512)
    stop = Event()
    stop.set()
    with pytest.raises(InterruptedError):
        network.download(info, stop, 512)
    response.assert_called_once()
