"""Check Python syntax without importing startup or packaging code."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCES = sorted(ROOT.glob("*.py"))
for directory in ("game", "properties", "scraping", "ui", "updater"):
    SOURCES.extend(sorted((ROOT / directory).rglob("*.py")))


@pytest.mark.parametrize("source", SOURCES, ids=lambda path: path.relative_to(ROOT).as_posix())
def test_source_compiles(source):
    compile(source.read_bytes(), str(source), "exec", dont_inherit=True)
