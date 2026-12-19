import pytest
from PIL import Image

from quadrone.core import Transform
from quadrone.core.geometry import Geometry, Rect, mm_to_px
from quadrone.imaging.render import RenderCancelled, render


def geometry():
    return Geometry(
        Rect(0, 0, 2, 2),
        Rect(0.5, 0.5, 1.5, 1.5),
        Rect(0.4, 0.4, 1.6, 1.6),
        Rect(0.25, 0.25, 1.75, 1.75),
        None,
        (),
    )


def test_rotated_sheet_and_progress():
    image = Image.new("RGB", (40, 40), (40, 80, 120))
    progress = []
    result = render(
        image,
        Transform(0.1, 3, -1, 90),
        geometry(),
        reserve_mm=0,
        marks=False,
        progress=lambda a, b: progress.append((a, b)),
    )
    assert result.size == (mm_to_px(2), mm_to_px(2))
    assert result.getpixel((0, 0)) == (255, 255, 255)
    assert result.getpixel((12, 12)) == (40, 80, 120)
    assert progress[-1] == (result.height, result.height)
    result.close()
    image.close()


def test_cancel_midway_keeps_source_open():
    image = Image.new("L", (40, 40), 30)
    rows = []
    with pytest.raises(RenderCancelled):
        render(
            image,
            Transform(0.1, 3, -1, 90),
            geometry(),
            reserve_mm=0,
            marks=False,
            progress=lambda a, b: rows.append(a),
            cancelled=lambda: len(rows) >= 5,
        )
    assert len(rows) == 5
    assert image.getpixel((0, 0)) == 30
    image.close()
