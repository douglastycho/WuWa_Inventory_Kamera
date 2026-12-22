"""Keep stable references for scanners that import individual catalogs."""

from properties.storage import ROOT, loadFile

TERMINAL = "PrefabTextItem_1547656443_Text"
CLAIM = "PrefabTextItem_128820487_Text"
ACTIVATED = "PrefabTextItem_3963945691_Text"
CATALOGS = {name: {} for name in (
    "items", "weapons", "characters", "echoes", "achievements", "echoStats", "definedText"
)}
CATALOGS["sonataName"] = []
REQUIRED = {
    "characters": ("characters", "weapons"),
    "weapons": ("weapons", "items"),
    "devItems": ("items",),
    "resources": ("items",),
    "echoes": ("echoes", "echoStats", "sonataName"),
    "achievements": ("achievements",),
}


def text(value):
    return isinstance(value, str) and bool(value.strip())


def positive(value):
    return type(value) is int and value > 0


def valid_catalog(name, data):
    if not data:
        return False
    if name == "sonataName":
        return (isinstance(data, (list, dict)) and all(map(text, data))
                and (isinstance(data, list) or all(map(positive, data.values()))))
    if not isinstance(data, dict) or not all(map(text, data)):
        return False
    if name in ("items", "weapons"):
        return all(
            isinstance(row, dict) and positive(row.get("id")) and text(row.get("name"))
            and (name != "weapons" or positive(row.get("rarity")))
            for row in data.values()
        )
    if name in ("echoStats", "definedText"):
        return all(map(text, data.values()))
    return all(map(positive, data.values()))


def read_catalogs(directory=None):
    directory = directory or ROOT / "data"
    result = {}
    for name in CATALOGS:
        result[name] = loadFile(
            directory / f"{name}.json", [] if name == "sonataName" else {},
            validate=lambda data: valid_catalog(name, data),
        )
    return result


def install_catalogs(data):
    for name, target in CATALOGS.items():
        value = data.get(name)
        if valid_catalog(name, value):
            target.clear()
            if isinstance(target, list):
                target.extend(value)
            else:
                target.update(value)


def available(scanner):
    labels = CATALOGS["definedText"]
    extra = {"characters": ACTIVATED, "achievements": CLAIM}.get(scanner)
    return bool(labels.get(TERMINAL) and (not extra or labels.get(extra))
                and all(CATALOGS[key] for key in REQUIRED[scanner]))
