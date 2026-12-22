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


def test_offset_syncs_photo_zoom_and_preserves_navigation():
    from dataclasses import replace

    from PySide6.QtCore import QPointF

    app = QApplication.instance() or QApplication([])
    window = Window()
    recipe = Recipe(Source("sintetico", 600, 800), Canvas(40, 60))
    front = geometry(recipe.canvas, recipe.sides).front
    recipe = replace(recipe, transform=fill(recipe.source, front))
    window.set_document(recipe)
    window.photo_zoom.setValue(2)
    window.rotation.setValue(25)
    window.preview.zoom = 2.4
    window.preview.pan = QPointF(13, -17)
    window.border_offset.setValue(8)
    assert window.photo_zoom.value() == 1
    assert window.document.transform == fill(
        recipe.source, front, rotation_deg=25, reserve_mm=8
    )
    assert window.preview.zoom == 2.4
    assert window.preview.pan == QPointF(13, -17)
    window.photo_zoom.setValue(1.1)
    assert window.document.transform.scale_mm_per_px == pytest.approx(
        fill(recipe.source, front, rotation_deg=25, reserve_mm=8).scale_mm_per_px * 1.1
    )
    window.close()
    app.processEvents()


def test_mode_preserves_exact_external_offset_and_crop():
    from dataclasses import replace

    from quadrone.core import BorderSettings

    app = QApplication.instance() or QApplication([])
    window = Window()
    recipe = Recipe(
        Source("sintetico", 600, 800),
        Canvas(40, 60),
        borders=BorderSettings(reserve_mm=3.125),
    )
    recipe = replace(
        recipe,
        transform=fill(
            recipe.source,
            geometry(recipe.canvas, recipe.sides).front,
            reserve_mm=3.125,
            zoom=2,
            offset_x_mm=4,
        ),
    )
    window.set_document(recipe)
    window.border_mode.setCurrentIndex(1)
    window.border_sides["left"].setCurrentIndex(3)
    assert window.document.borders.reserve_mm == 3.125
    assert window.document.transform == recipe.transform
    window.close()
    app.processEvents()


@pytest.mark.parametrize("size", [(400, 600), (401, 601)])
def test_eyedropper_exact_pixel_and_space_pan(size):
    from dataclasses import replace

    from PySide6.QtCore import QPoint, QPointF, Qt
    from PySide6.QtGui import QImage, QTransform
    from PySide6.QtTest import QTest

    from quadrone.ui.__main__ import Preview

    app = QApplication.instance() or QApplication([])
    preview = Preview()
    preview.resize(*size)
    recipe = Recipe(Source("sintetico", 600, 800), Canvas(40, 60))
    front = geometry(recipe.canvas, recipe.sides).front
    recipe = replace(recipe, transform=fill(recipe.source, front, rotation_deg=17))
    preview.document = recipe
    image = QImage(600, 800, QImage.Format.Format_RGB32)
    for y in range(800):
        for x in range(600):
            image.setPixelColor(x, y, QColor(x % 256, y % 256, (x + y) % 256))
    preview.pixmap = QPixmap.fromImage(image)
    preview.zoom = 1.7
    preview.pan = QPointF(13, -11)
    preview.picking = True
    preview.show()
    app.processEvents()
    # Costruire la trasformazione effettiva del paint, indipendente dall'inversa.
    matrix = QTransform()
    center = QPointF(preview.rect().center())
    matrix.translate(center.x() + preview.pan.x(), center.y() + preview.pan.y())
    matrix.scale(preview.zoom, preview.zoom)
    matrix.translate(-center.x(), -center.y())
    matrix.translate(preview.width() / 2, preview.height() / 2)
    matrix.scale(preview.sheet_scale(), preview.sheet_scale())
    matrix.translate(-(front.x0 + front.x1) / 2, -(front.y0 + front.y1) / 2)
    matrix.translate(recipe.transform.x_mm, recipe.transform.y_mm)
    matrix.rotate(recipe.transform.rotation_deg)
    matrix.scale(recipe.transform.scale_mm_per_px, recipe.transform.scale_mm_per_px)
    click = QPoint(203, 298)
    source = matrix.inverted()[0].map(QPointF(click))
    expected = image.pixelColor(int(source.x()), int(source.y()))
    samples = []
    preview.sampled.connect(samples.append)
    QTest.mouseClick(preview, Qt.MouseButton.LeftButton, pos=click)
    assert samples == [expected.getRgb()[:3]]
    samples.clear()
    old_pan = QPointF(preview.pan)
    QTest.keyPress(preview, Qt.Key.Key_Space)
    QTest.mousePress(preview, Qt.MouseButton.LeftButton, pos=click)
    QTest.mouseMove(preview, click + QPoint(10, 15))
    QTest.mouseRelease(preview, Qt.MouseButton.LeftButton, pos=click + QPoint(10, 15))
    QTest.keyRelease(preview, Qt.Key.Key_Space)
    assert not samples
    assert preview.pan == old_pan + QPointF(10, 15)
    assert preview.picking
    preview.close()
    app.processEvents()
