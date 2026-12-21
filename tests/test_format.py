"""Regressioni formato desktop, senza fotografie o dispositivi."""

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from quadrone.core import Canvas, Preset, Recipe, Source
from quadrone.ui.__main__ import Window


def test_format_events(tmp_path):
    app = QApplication.instance() or QApplication([])
    window = Window()
    window.show()
    app.processEvents()
    assert all(not c.isEnabled() for c in window.format_controls)
    original = Recipe(Source("sintetico", 600, 800), Canvas(400.5, 600.25))
    window.set_document(original)
    window.height_mm.setValue(407)
    assert window.document.canvas == Canvas(400.5, 407)
    for index, preset in enumerate(Preset, 1):
        window.presets.setCurrentIndex(index)
        assert window.document.canvas == Canvas.from_preset(preset)
    for control, value in ((window.width_mm, "305"), (window.height_mm, "407")):
        control.setFocus()
        control.selectAll()
        QTest.keyClicks(control, value)
        QTest.keyClick(control, Qt.Key.Key_Return)
    assert window.document.canvas == Canvas(305, 407)
    previous = window.document
    for control in (window.width_mm, window.height_mm):
        control.setFocus()
        control.selectAll()
        QTest.keyClicks(control, "0")
        QTest.keyClick(control, Qt.Key.Key_Return)
        assert window.document == previous
    QTest.mouseClick(window.swap_format, Qt.MouseButton.LeftButton)
    assert window.document.canvas == Canvas(407, 305)
    QTest.mouseClick(window.swap_format, Qt.MouseButton.LeftButton)
    assert window.document == previous
    assert window.document.sides is original.sides
    window.set_document(original)
    window.invert_format()
    window.invert_format()
    assert window.document == original
    window.close()


def test_explicit_rounded_value_and_status():
    app = QApplication.instance() or QApplication([])
    window = Window()
    window.show()
    app.processEvents()
    original = Recipe(Source("sintetico", 600, 800), Canvas(400.5, 600.25))
    window.set_document(original)
    for control in (window.width_mm, window.height_mm):
        control.setFocus()
        QTest.keyClick(control, Qt.Key.Key_Tab)
    assert window.document == original
    for control in (window.width_mm, window.height_mm):
        control.setFocus()
        control.selectAll()
        QTest.keyClicks(control, "0")
        QTest.keyClick(control, Qt.Key.Key_Return)
        assert window.document == original
    for control, value, expected in (
        (window.width_mm, "400", Canvas(400, 600.25)),
        (window.height_mm, "600", Canvas(400, 600)),
    ):
        control.setFocus()
        control.selectAll()
        QTest.keyClicks(control, value)
        QTest.keyClick(control, Qt.Key.Key_Return)
        assert window.document.canvas == expected
    for operation in (lambda: window.presets.setCurrentIndex(1), window.invert_format):
        operation()
        status = window.statusBar().currentMessage()
        assert "600 × 800 px" in status
        assert "RGB" in status
        assert "300 PPI" in status
    window.close()
