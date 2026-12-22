"""Bordi Q36 su pixel sintetici, senza servizi o stampanti."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest

pytest.importorskip("PySide6")
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import QApplication

from quadrone.core import BorderMode, Canvas, Recipe, Source
from quadrone.core.geometry import geometry
from quadrone.core.transform import fill, to_source
from quadrone.ui.__main__ import Window


def test_global_override_offset_and_sample():
    app = QApplication.instance() or QApplication([])
    window = Window()
    source = Source("sintetico", 600, 800)
    recipe = Recipe(source, Canvas(40, 60))
    front = geometry(recipe.canvas, recipe.sides).front
    from dataclasses import replace

    recipe = replace(recipe, transform=fill(source, front))
    window.set_document(recipe)
    window.preview.pixmap = QPixmap(600, 800)
    window.preview.pixmap.fill(QColor(13, 61, 127))
    window.border_mode.setCurrentIndex(1)
    window.border_sides["left"].setCurrentIndex(3)
    assert window.document.borders.effective("left") == BorderMode.EXTEND
    assert window.document.borders.effective("right") == BorderMode.MIRROR
    window.border_offset.setValue(8)
    assert window.document.borders.reserve_mm == 8
    for x in (front.x0 - 8, front.x1 + 8):
        for y in (front.y0 - 8, front.y1 + 8):
            sx, sy = to_source(window.document.transform, x, y)
            assert -1e-8 <= sx <= 600 + 1e-8
            assert -1e-8 <= sy <= 800 + 1e-8
    window.sample_border((13, 61, 127))
    assert window.document.borders.color == (13, 61, 127)
    assert window.document.borders.mode == BorderMode.SOLID
    assert window.document.borders.effective("left") == BorderMode.EXTEND
    window.border_reset.click()
    assert not window.document.borders.overrides
    image = window.preview.border_preview()
    assert image.pixelColor(0, 0).getRgb()[:3] == (13, 61, 127)
    window.set_document(None)
    assert not window.border_pick.isEnabled()
    window.close()
    app.processEvents()
