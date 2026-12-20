import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QFocusEvent, QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton

from quadrone.ui.__main__ import Window


def test_navigation_events_and_render():
    app = QApplication.instance() or QApplication([])
    w = Window()
    w.show()
    app.processEvents()
    from PIL import Image

    from quadrone.core import Canvas, Recipe, Source, Transform
    from quadrone.core.geometry import Geometry, Rect
    from quadrone.imaging.render import render

    image = Image.new("RGB", (40, 40))
    image.putdata([(x * 6, y * 6, (x + y) * 3) for y in range(40) for x in range(40)])
    geometry = Geometry(
        Rect(0, 0, 2, 2),
        Rect(0.5, 0.5, 1.5, 1.5),
        Rect(0.4, 0.4, 1.6, 1.6),
        Rect(0.25, 0.25, 1.75, 1.75),
        None,
        (),
    )
    recipe = Recipe(
        Source("sintetico", 40, 40), Canvas(2, 2), transform=Transform(0.1, 0, 0, 15)
    )
    w.set_document(recipe)

    def pixels():
        result = render(
            image, w.document.transform, geometry, reserve_mm=0, marks=False
        )
        data = result.tobytes()
        result.close()
        return data

    before = pixels()
    p = w.preview
    p.setFocus()
    app.processEvents()
    old = p.zoom
    pos = QPointF(35, 45)
    e = QWheelEvent(
        pos,
        p.mapToGlobal(QPoint(35, 45)),
        QPoint(),
        QPoint(0, 120),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    app.sendEvent(p, e)
    assert p.zoom > old
    QTest.keyPress(p, Qt.Key.Key_Space)
    assert p.space
    QTest.mousePress(p, Qt.MouseButton.LeftButton, pos=QPoint(40, 40))
    QTest.mouseMove(p, QPoint(70, 60))
    QTest.mouseRelease(p, Qt.MouseButton.LeftButton, pos=QPoint(70, 60))
    assert p.pan.manhattanLength() > 0
    app.sendEvent(p, QFocusEvent(QFocusEvent.Type.FocusOut))
    assert not p.space and p.drag is None
    assert pixels() == before
    buttons = [b for b in w.findChildren(QPushButton) if b.text() == "Adatta vista"]
    assert len(buttons) == 1
    QTest.mouseClick(buttons[0], Qt.MouseButton.LeftButton)
    assert p.zoom == 1 and p.pan.isNull()
    print("wheel, spazio, drag, focus-out, Adatta: OK")
    assert pixels() == before
    w.close()
