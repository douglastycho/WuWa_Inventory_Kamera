"""Paths and validated, atomic JSON storage shared by GUI and workers."""

import json
import logging
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[1]
logger = logging.getLogger(__name__)


def loadFile(filePATH, default=None, *, validate=None):
    path = ROOT / filePATH
    fallback = {} if default is None else default.copy()
    try:
        with path.open(encoding="utf-8-sig") as stream:
            value = json.load(stream)
        keys_only = isinstance(fallback, list) and isinstance(value, dict)
        if not keys_only and not isinstance(value, type(fallback)):
            raise ValueError("Unexpected JSON container")
        if validate and not validate(value):
            raise ValueError("Unexpected JSON schema")
        return list(value) if keys_only else value
    except FileNotFoundError:
        logger.debug("Missing local file: %s", path)
    except (ValueError, OSError, RecursionError) as exc:
        logger.warning("Cannot load %s: %s", path, exc)
    return fallback


def atomic_write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = NamedTemporaryFile(dir=path.parent, delete=False)
    temp = Path(stream.name)
    try:
        with stream:
            stream.write(content)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def save_json(path, data):
    atomic_write(path, json.dumps(data, ensure_ascii=False, allow_nan=False, indent=4).encode())
