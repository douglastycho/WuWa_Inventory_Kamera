"""Build all derived catalogs in memory before publishing validated files."""

import json
import re
from pathlib import Path

from properties.catalogs import ACTIVATED, CLAIM, TERMINAL, positive, text, valid_catalog
from properties.storage import ROOT, atomic_write, save_json
from updater.network import blob_id, download, metadata

BASE = "Dimbreath/WutheringData/contents/"
STATS = {
    'PropertyIndex_10003_Name': 'hp',
    'PropertyIndex_10007_Name': 'atk',
    'PropertyIndex_10008_Name': 'cr',
    'PropertyIndex_10009_Name': 'cd',
    'PropertyIndex_10010_Name': 'def',
    'PropertyIndex_10011_Name': 'er',
    'PropertyIndex_10014_Name': 'skillDmg',
    'PropertyIndex_10017_Name': 'basicAttack',
    'PropertyIndex_10018_Name': 'heavyAttack',
    'PropertyIndex_10019_Name': 'liberationDmg',
    'PropertyIndex_10022_Name': 'glacio',
    'PropertyIndex_10023_Name': 'fusion',
    'PropertyIndex_10024_Name': 'electro',
    'PropertyIndex_10025_Name': 'aero',
    'PropertyIndex_10026_Name': 'spectro',
    'PropertyIndex_10027_Name': 'havoc',
    'PropertyIndex_10035_Name': 'healing'
}


def discover_languages(stop, directory):
    """Keep language discovery optional and independent of the current session."""
    from babel import Locale, UnknownLocaleError

    entries = metadata(BASE + "TextMap", stop)
    if not isinstance(entries, list):
        raise ValueError("Invalid language listing")
    languages = {}
    for entry in entries:
        if not isinstance(entry, dict) or entry.get("type") != "dir":
            continue
        code = entry.get("name")
        if not text(code) or not re.fullmatch(r"[a-zA-Z]+(?:-[a-zA-Z]+)*", code):
            continue
        try:
            name = Locale.parse(code, sep="-").get_display_name()
        except (ValueError, UnknownLocaleError):
            continue
        if name:
            languages[name.capitalize()] = code
    if languages.get("English") != "en":
        raise ValueError("Language listing missing English")
    if not stop.is_set():
        save_json(directory / "languages.json", languages)


def normalize(value):
    if not text(value):
        raise ValueError("Expected a non-empty translation")
    return value.lower().replace(" ", "")


def records(rows, translations, weapon=False):
    if not isinstance(rows, list):
        raise ValueError("Invalid item table")
    result = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Invalid item record")
        key = row["WeaponName" if weapon else "Name"]
        item_id = row["ModelId" if weapon else "Id"]
        if not text(key) or not positive(item_id):
            raise ValueError("Invalid item name or ID")
        if key not in translations:
            raise ValueError(f"Missing translation for {key}")
        name = translations[key]
        entry = {"name": name, "id": item_id}
        icon = row.get("Icon")
        if text(icon) and "/Image/" in icon:
            entry["image"] = icon.split("/Image/")[-1].rsplit(".", 1)[0] + ".png"
        if weapon:
            entry["rarity"] = row["QualityId"]
        result[normalize(name)] = entry
    return result


def build_catalogs(labels, items, weapons):
    if not isinstance(labels, dict):
        raise ValueError("Invalid translation map")

    def names(prefix, limit=None):
        pattern = re.compile(rf"{prefix}_(\d+)_Name")
        result = {}
        for key, value in labels.items():
            match = pattern.fullmatch(key)
            if match and (limit is None or int(match[1]) < limit):
                result[value if prefix == "Achievement" else normalize(value)] = int(match[1])
        return result

    result = {
        "items": records(items, labels),
        "weapons": records(weapons, labels, True),
        "characters": names("RoleInfo", 5000),
        "echoes": names("MonsterInfo", 350000000),
        "achievements": names("Achievement"),
        "sonataName": names("PhantomFetter"),
        "echoStats": {normalize(labels[key]).replace(".", ""): stat for key, stat in STATS.items()},
        "definedText": {key: normalize(labels[key]).replace("-", "").strip()
                        for key in (TERMINAL, CLAIM, ACTIVATED)},
    }
    for name, data in result.items():
        if not valid_catalog(name, data):
            raise ValueError(f"Invalid or empty catalog: {name}")
    return result


def update_data(language, stop, directory=None):
    directory = directory or ROOT / "data"
    sources = []
    changed = {}
    for remote in (f"TextMap/{language}/MultiText.json", "ConfigDB/ItemInfo.json", "ConfigDB/WeaponConf.json"):
        path = directory / Path(remote).name
        info = metadata(BASE + remote, stop)
        if (not isinstance(info, dict) or info.get("name") != path.name
                or info.get("type") != "file" or not positive(info.get("size"))):
            raise ValueError(f"Invalid metadata for {path.name}")
        content = path.read_bytes() if path.is_file() else b""
        if len(content) != info['size'] or blob_id(content) != info.get("sha"):
            content = download(info, stop, 64 << 20)
            changed[path] = content
        sources.append(json.loads(content))

    catalogs = build_catalogs(*sources)
    if stop.is_set():
        return
    for path, content in changed.items():
        atomic_write(path, content)
    for name, data in catalogs.items():
        save_json(directory / f"{name}.json", data)
    return catalogs
