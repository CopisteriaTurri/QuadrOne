"""Campioni fisici sintetici, senza immagini o dispositivi."""

import pytest

from quadrone.core import Canvas, Preset
from quadrone.core.geometry import geometry, mm_to_px


def test_reference():
    g = geometry(Canvas(400, 600))
    assert (g.sheet.width, g.sheet.height) == (480, 680)
    assert (g.sheet.raster().width, g.sheet.raster().height) == (5669, 8031)


@pytest.mark.parametrize("preset", list(Preset))
def test_inverted_presets(preset):
    a = geometry(Canvas.from_preset(preset))
    b = geometry(Canvas.from_preset(preset, landscape=True))
    for name in ("sheet", "front", "sides", "graphic", "safety"):
        x, y = getattr(a, name).raster(), getattr(b, name).raster()
        assert (x.x0, x.y0, x.x1, x.y1) == (y.y0, y.x0, y.y1, y.x1)


def test_odd_absolute_edges():
    g = geometry(Canvas(403, 607))
    r = g.front.raster()
    assert r.width == mm_to_px(443) - mm_to_px(40)
    assert r.height == mm_to_px(647) - mm_to_px(40)
    assert r.width + r.x0 + (g.sheet.raster().x1 - r.x1) == g.sheet.raster().width


def test_small_safety():
    g = geometry(Canvas(20, 10))
    assert g.safety is None
    assert g.warnings


def test_rectangles_and_insufficient_bleed():
    from quadrone.core import Sides
    from quadrone.core.geometry import Rect

    g = geometry(Canvas(400, 600))
    assert g.front == Rect(40, 40, 440, 640)
    assert g.sides == Rect(20, 20, 460, 660)
    assert g.graphic == Rect(10, 10, 470, 670)
    assert g.safety == Rect(50, 50, 430, 630)
    g = geometry(Canvas(400, 600), Sides(thickness_mm=20, bleed_mm=0))
    assert g.sides == Rect(-10, -10, 430, 630)
    assert g.sides.raster().x0 == -118
    assert g.warnings
