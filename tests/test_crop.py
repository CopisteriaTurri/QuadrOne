"""Ritaglio sintetico: coordinate fisiche, riserva e reset."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from quadrone.core import Canvas, Recipe, Source
from quadrone.core.geometry import geometry
from quadrone.core.transform import fill, to_sheet, to_source
from quadrone.ui.__main__ import Window


def test_crop_controls_and_reserve():
    app = QApplication.instance() or QApplication([])
    window = Window()
    source = Source("sintetico", 600, 800)
    canvas = Canvas(40, 60)
    front = geometry(canvas, Recipe(source, canvas).sides).front
    recipe = Recipe(source, canvas, transform=fill(source, front))
    window.set_document(recipe)
    assert window.document == recipe
    window.photo_zoom.setValue(2)
    window.show()
    app.processEvents()
    window.preview.pixmap = QPixmap(600, 800)
    before = window.document.transform
    QTest.mousePress(window.preview, Qt.MouseButton.LeftButton, pos=QPoint(100, 100))
    QTest.mouseMove(window.preview, QPoint(105, 107))
    QTest.mouseRelease(window.preview, Qt.MouseButton.LeftButton, pos=QPoint(105, 107))
    assert window.document.transform != before
    center = to_sheet(window.document.transform, 300, 400)
    window.rotation.setValue(35)
    assert to_sheet(window.document.transform, 300, 400) == pytest.approx(center)
    transform = window.document.transform
    for x in (front.x0 - 3, front.x1 + 3):
        for y in (front.y0 - 3, front.y1 + 3):
            sx, sy = to_source(transform, x, y)
            assert 0 <= sx <= 600
            assert 0 <= sy <= 800
            assert to_sheet(transform, sx, sy) == pytest.approx((x, y))
    window.reset_crop.click()
    assert window.document == recipe
    assert window.preview.document == recipe
    window.close()
    app.processEvents()


@pytest.mark.parametrize("zoom", [0.4, 1.23456, 35])
def test_drag_preserves_exact_model_after_format(zoom):
    from dataclasses import replace

    app = QApplication.instance() or QApplication([])
    window = Window()
    source = Source("sintetico", 600, 800)
    recipe = Recipe(source, Canvas(400, 600))
    front = geometry(recipe.canvas, recipe.sides).front
    transform = fill(source, front, zoom=max(1, zoom), rotation_deg=12.3456)
    transform = replace(
        transform, scale_mm_per_px=transform.scale_mm_per_px * min(1, zoom)
    )
    window.set_document(replace(recipe, transform=transform))
    window.apply_format(Canvas(300, 400))
    window.move_photo(1, 1)
    assert window.document.transform.scale_mm_per_px == transform.scale_mm_per_px
    assert window.document.transform.rotation_deg == transform.rotation_deg
    assert window.preview.document == window.document
    window.close()
    app.processEvents()


def test_independent_controls_preserve_precision():
    from dataclasses import replace

    app = QApplication.instance() or QApplication([])
    w = Window()
    r = Recipe(Source("sintetico", 600, 800), Canvas(400, 600))
    front = geometry(r.canvas, r.sides).front
    w.set_document(
        replace(r, transform=fill(r.source, front, zoom=1.23456, rotation_deg=12.3456))
    )
    w.photo_zoom.setValue(2)
    assert w.document.transform.rotation_deg == 12.3456
    w.set_document(
        replace(r, transform=fill(r.source, front, zoom=1.23456, rotation_deg=12.3456))
    )
    w.rotation.setValue(25)
    minimum = fill(r.source, front, rotation_deg=25)
    assert (
        w.document.transform.scale_mm_per_px / minimum.scale_mm_per_px
        == pytest.approx(1.23456)
    )
    w.apply_format(Canvas(300, 400))
    minimum = fill(
        r.source, geometry(w.document.canvas, r.sides).front, rotation_deg=25
    )
    assert w.photo_zoom.value() == pytest.approx(
        w.document.transform.scale_mm_per_px / minimum.scale_mm_per_px, abs=0.005
    )
    w.close()
    app.processEvents()
