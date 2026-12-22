"""Optional icons. Never replace a cached image with a failed download."""

import re

from properties.storage import ROOT, atomic_write
from updater.network import download, metadata

BASE = "Stormy-Waves/WW_Icon/contents/UIResources/Common/Image/"
FOLDERS = ("IconA", "IconC", "IconCook", "IconMout", "IconMst", "IconRup", "IconTask", "IconWup", "IconWeapon")


def update_assets(stop, directory=None):
    directory = directory or ROOT / "assets"
    for folder in FOLDERS:
        if stop.is_set():
            return
        entries = metadata(BASE + folder, stop)
        if not isinstance(entries, list) or not entries:
            raise ValueError(f"Invalid icon listing: {folder}")
        for entry in entries:
            if stop.is_set():
                return
            name = entry.get("name") if isinstance(entry, dict) else None
            if not isinstance(name, str) or not re.fullmatch(r"[\w.-]+\.png", name, re.I):
                continue
            path = directory / folder / name
            if path.is_file():
                continue
            data = download(entry, stop, 8 << 20)
            import cv2
            import numpy as np

            if not data.startswith(b"\x89PNG\r\n\x1a\n") or cv2.imdecode(
                np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_UNCHANGED
            ) is None:
                raise ValueError(f"Invalid PNG: {name}")
            if not stop.is_set():
                atomic_write(path, data)
