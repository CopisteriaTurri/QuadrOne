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
