"""Exercise only pure geometry code, without Qt, OCR, or Windows input."""

import pickle

import pytest

from game.screenInfo import ScreenInfo


@pytest.mark.parametrize(
    ("size", "ratio", "terminal"),
    [
        ((1920, 1080), (16, 9), (140, 40, 150, 40)),
        ((1680, 1050), (16, 10), (125, 32, 150, 40)),
        ((2560, 1440), (16, 9), (186, 53, 200, 53)),
    ],
)
def test_terminal_region(size, ratio, terminal):
    screen = ScreenInfo(*size)
    assert screen.getRatio() == ratio
    region = screen.terminal
    assert (region.x, region.y, region.w, region.h) == terminal


def test_scaling_preserves_reference_regions():
    ScreenInfo(1280, 720)
    shell = ScreenInfo(1920, 1080).shell
    assert (shell.x, shell.y, shell.w, shell.h) == (1255, 38, 165, 50)


def test_worker_serialization_preserves_monitor_and_nested_coordinates():
    screen = ScreenInfo(1920, 1080, monitor=2)
    restored = pickle.loads(pickle.dumps(screen))
    assert (restored.width, restored.height, restored.monitor) == (1920, 1080, 2)
    assert restored.scrapers.weapons.x == 81.5
    assert restored.scroll.characters.y == -56
