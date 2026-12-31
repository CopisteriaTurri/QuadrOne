"""Crocini Q37 su pixel sintetici, senza servizi o stampanti."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest

pytest.importorskip("PySide6")
from dataclasses import replace

from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import QApplication

from quadrone.core import (
    Canvas,
    MarkMode,
    MarksSettings,
    Recipe,
    Source,
)
from quadrone.core.geometry import geometry
from quadrone.core.transform import fill
from quadrone.imaging.marks import segments
from quadrone.ui.__main__ import Window


def _recipe():
    return Recipe(Source("sintetico", 600, 800), Canvas(400, 600))


def _window_with_photo():
    QApplication.instance() or QApplication([])
    window = Window()
    window.set_document(_recipe())
    window.preview.pixmap = QPixmap(600, 800)
    window.preview.pixmap.fill(QColor(13, 61, 127))
    return window


def test_marks_controls_disabled_without_document():
    app = QApplication.instance() or QApplication([])
    window = Window()
    for control in (
        window.marks_enabled,
        window.marks_mode,
        window.marks_color,
        window.marks_distance,
        window.marks_width,
    ):
        assert not control.isEnabled()
    assert window.marks_warning.text() == ""
    window.close()
    app.processEvents()


def test_marks_initial_values_and_output_switch():
    app = QApplication.instance() or QApplication([])
    window = _window_with_photo()
    assert window.marks_enabled.isEnabled()
    assert window.marks_enabled.isChecked()
    assert window.document.output.marks is True
    assert window.marks_mode.currentData() == MarkMode.AUTO
    assert window.marks_distance.value() == 10.0
    assert window.marks_width.value() == 0.5
    assert window.marks_warning.text() == ""
    window.marks_enabled.setChecked(False)
    assert window.document.output.marks is False
    assert window.document.marks.distance_mm == 10.0
    assert window.document.marks.width_pt == 0.5
    window.marks_enabled.setChecked(True)
    assert window.document.output.marks is True
    assert window.document.marks.distance_mm == 10.0
    window.close()
    app.processEvents()


def test_marks_edit_distance_width_and_mode():
    app = QApplication.instance() or QApplication([])
    window = _window_with_photo()
    window.marks_distance.setValue(5)
    assert window.document.marks.distance_mm == 5.0
    assert window.document.output.marks is True
    window.marks_width.setValue(1.5)
    assert window.document.marks.width_pt == 1.5
    window.marks_mode.setCurrentIndex(window.marks_mode.findData(MarkMode.BLACK))
    assert window.document.marks.mode == MarkMode.BLACK
    assert not window.marks_color.isEnabled()
    window.marks_mode.setCurrentIndex(window.marks_mode.findData(MarkMode.CUSTOM))
    assert window.document.marks.mode == MarkMode.CUSTOM
    assert window.marks_color.isEnabled()
    window.close()
    app.processEvents()


def test_marks_incompatible_geometry_warning():
    app = QApplication.instance() or QApplication([])
    window = _window_with_photo()
    window.marks_distance.setValue(100)
    assert "incompatibile" in window.marks_warning.text()
    window.marks_distance.setValue(10)
    assert window.marks_warning.text() == ""
    window.marks_enabled.setChecked(False)
    window.marks_distance.setValue(100)
    assert window.marks_warning.text() == ""
    window.close()
    app.processEvents()


def test_marks_custom_color_via_recipe():
    app = QApplication.instance() or QApplication([])
    window = Window()
    recipe = Recipe(Source("sintetico", 600, 800), Canvas(400, 600))
    recipe = replace(
        recipe, marks=MarksSettings(mode=MarkMode.CUSTOM, color=(20, 80, 140))
    )
    window.set_document(recipe)
    assert window.marks_mode.currentData() == MarkMode.CUSTOM
    assert "#14508c" in window.marks_color.text()
    assert window.marks_color.isEnabled()
    window.close()
    app.processEvents()


def test_marks_settings_preserved_across_document_switch():
    app = QApplication.instance() or QApplication([])
    window = Window()
    custom = Recipe(Source("sintetico", 600, 800), Canvas(400, 600))
    custom = replace(
        custom,
        output=replace(custom.output, marks=False),
        marks=MarksSettings(
            mode=MarkMode.CUSTOM, color=(1, 2, 3), distance_mm=7.5, width_pt=2.0
        ),
    )
    window.set_document(custom)
    assert window.document.output.marks is False
    assert not window.marks_enabled.isChecked()
    assert window.document.marks.mode == MarkMode.CUSTOM
    assert window.document.marks.color == (1, 2, 3)
    assert window.marks_distance.value() == 7.5
    assert window.marks_width.value() == 2.0
    window.set_document(_recipe())
    assert window.document.output.marks is True
    assert window.marks_enabled.isChecked()
    assert window.document.marks.distance_mm == 10.0
    window.close()
    app.processEvents()


def test_marks_auto_contrast_per_segment():
    app = QApplication.instance() or QApplication([])
    window = _window_with_photo()
    preview = window.preview
    geo = geometry(window.document.canvas, window.document.sides)
    dark = QColor(13, 61, 127)
    assert dark.lightness() < 128
    for seg in segments(geo, distance_mm=10):
        color = preview.marks_auto_color(seg)
        assert color == QColor("#ffffff")
    window.close()
    app.processEvents()


def test_marks_auto_contrast_white_background():
    app = QApplication.instance() or QApplication([])
    window = Window()
    window.set_document(_recipe())
    window.preview.pixmap = QPixmap(600, 800)
    window.preview.pixmap.fill(QColor(255, 255, 255))
    geo = geometry(window.document.canvas, window.document.sides)
    for seg in segments(geo, distance_mm=10):
        assert window.preview.marks_auto_color(seg) == QColor("#000000")
    window.close()
    app.processEvents()


def test_marks_preview_draws_custom_ink():
    from unittest.mock import patch

    from PySide6.QtWidgets import QColorDialog

    ink = (170, 40, 90)
    app = QApplication.instance() or QApplication([])
    window = _window_with_photo()
    window.marks_mode.setCurrentIndex(window.marks_mode.findData(MarkMode.CUSTOM))
    with patch.object(QColorDialog, "getColor", return_value=QColor(*ink)):
        window.marks_color.click()
    assert window.document.marks.color == ink
    assert window.preview.document is window.document
    window.preview.resize(900, 600)
    window.preview.show()
    app.processEvents()
    image = window.preview.grab().toImage()
    found = any(
        all(abs(image.pixelColor(x, y).getRgb()[i] - ink[i]) < 10 for i in range(3))
        for y in range(0, image.height(), 2)
        for x in range(0, image.width(), 2)
    )
    assert found, "nessun pixel della tinta personalizzata nel preview"
    window.marks_enabled.setChecked(False)
    app.processEvents()
    image = window.preview.grab().toImage()
    found = any(
        all(abs(image.pixelColor(x, y).getRgb()[i] - ink[i]) < 10 for i in range(3))
        for y in range(0, image.height(), 2)
        for x in range(0, image.width(), 2)
    )
    assert not found, "crocini visibili dopo disattivazione"
    window.close()
    app.processEvents()


def test_marks_controls_reachable_by_focus():
    app = QApplication.instance() or QApplication([])
    window = _window_with_photo()
    window.show()
    app.processEvents()
    for control in (
        window.marks_enabled,
        window.marks_mode,
        window.marks_distance,
        window.marks_width,
    ):
        control.setFocus()
        app.processEvents()
        assert control.hasFocus(), f"controllo non raggiungibile: {control}"
    window.close()
    app.processEvents()


def test_color_preserves_existing_measurements():
    app = QApplication.instance() or QApplication([])
    window = Window()
    settings = MarksSettings(distance_mm=125, width_pt=0.05)
    window.set_document(replace(_recipe(), marks=settings))
    assert window.marks_distance.value() == 125
    assert window.marks_width.value() == 0.05
    window.marks_mode.setCurrentIndex(window.marks_mode.findData(MarkMode.BLACK))
    assert window.document.marks == replace(settings, mode=MarkMode.BLACK)
    window.close()
    app.processEvents()


def test_marks_width_small_value_dynamic_precision():
    app = QApplication.instance() or QApplication([])
    window = Window()
    settings = MarksSettings(width_pt=0.001)
    window.set_document(replace(_recipe(), marks=settings))
    assert window.marks_width.decimals() >= 3
    assert window.marks_width.value() == pytest.approx(0.001)

    text = window.marks_width.text().replace(
        window.marks_width.locale().decimalPoint(), "."
    )
    assert "0.001" in text
    # Il minimo del controllo resta sempre positivo: zero non è inviabile.
    assert window.marks_width.minimum() > 0
    window.marks_width.setValue(0)
    assert window.document.marks.width_pt > 0
    assert window.marks_width.value() > 0
    window.close()
    app.processEvents()


def test_border_preview_cache_reuse_on_marks_change():
    app = QApplication.instance() or QApplication([])
    window = _window_with_photo()
    first = window.preview.border_preview()
    window.marks_distance.setValue(6)
    assert window.preview.document is window.document
    assert window.preview.border_preview() is first
    window.marks_enabled.setChecked(False)
    assert window.preview.border_preview() is first
    window.close()
    app.processEvents()


def test_border_preview_cache_invalidated_on_borders_change():
    app = QApplication.instance() or QApplication([])
    window = _window_with_photo()
    first = window.preview.border_preview()
    window.border_offset.setValue(8)
    assert window.preview.border_preview() is not first
    window.close()
    app.processEvents()


def test_marks_auto_white_on_dark_sample_all_segments():
    app = QApplication.instance() or QApplication([])
    window = Window()
    recipe = _recipe()
    front = geometry(recipe.canvas, recipe.sides).front
    recipe = replace(recipe, transform=fill(recipe.source, front))
    window.set_document(recipe)
    window.preview.pixmap = QPixmap(600, 800)
    window.preview.pixmap.fill(QColor(0, 0, 0))
    geo = geometry(window.document.canvas, window.document.sides)
    segs = segments(geo, distance_mm=window.document.marks.distance_mm)
    assert len(segs) == 8
    for seg in segs:
        assert window.preview.marks_auto_color(seg) == QColor("#ffffff")
    window.close()
    app.processEvents()
