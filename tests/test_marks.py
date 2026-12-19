import pytest
from PIL import Image

from quadrone.core import Canvas, Sides
from quadrone.core.geometry import geometry, mm_to_px
from quadrone.imaging.marks import Segment, draw_marks, segments


def test_physical_segments():
    g = geometry(Canvas(400, 600))
    assert segments(g) == (
        Segment(40, 0, 40, 30),
        Segment(440, 0, 440, 30),
        Segment(40, 650, 40, 680),
        Segment(440, 650, 440, 680),
        Segment(0, 40, 30, 40),
        Segment(0, 640, 30, 640),
        Segment(450, 40, 480, 40),
        Segment(450, 640, 480, 640),
    )
    with pytest.raises(ValueError):
        segments(g, distance_mm=40)


@pytest.mark.parametrize(
    "background,mode,ink",
    [
        (255, "black", 0),
        (0, "white", 255),
        (255, "auto", 0),
        (0, "auto", 255),
        (255, "custom", 80),
    ],
)
def test_ink_and_width(background, mode, ink):
    g = geometry(Canvas(10, 10), Sides(2, 3))
    original = Image.new(
        "L", (mm_to_px(g.sheet.width), mm_to_px(g.sheet.height)), background
    )
    result = draw_marks(original, g, mode=mode, color=ink if mode == "custom" else None)
    center = g.front.x0 * 300 / 25.4
    y = 2
    coverage = sum(
        abs(result.getpixel((x, y)) - background) / abs(ink - background)
        for x in range(int(center) - 3, int(center) + 4)
    )
    assert coverage == pytest.approx(0.5 * 300 / 72, abs=0.02)
    assert original.getpixel((int(center), y)) == background
    assert result.getpixel((int(center), mm_to_px(g.front.y0 - 10) + 1)) == background


def test_gray_rejects_singleton_tuple():
    g = geometry(Canvas(10, 10), Sides(2, 3))
    image = Image.new("L", (mm_to_px(g.sheet.width), mm_to_px(g.sheet.height)), 255)
    with pytest.raises(ValueError, match="Tinta incompatibile"):
        draw_marks(image, g, mode="custom", color=(80,))


@pytest.mark.parametrize(
    "background,mode,color,expected",
    [
        ((255, 255, 255), "black", None, (0, 0, 0)),
        ((0, 0, 0), "white", None, (255, 255, 255)),
        ((255, 255, 255), "auto", None, (0, 0, 0)),
        ((0, 0, 0), "auto", None, (255, 255, 255)),
        ((255, 255, 255), "custom", (20, 80, 140), (20, 80, 140)),
    ],
)
def test_rgb_inks(background, mode, color, expected):
    g = geometry(Canvas(10, 10), Sides(2, 3))
    image = Image.new(
        "RGB", (mm_to_px(g.sheet.width), mm_to_px(g.sheet.height)), background
    )
    result = draw_marks(image, g, mode=mode, color=color)
    center = int(g.front.x0 * 300 / 25.4)
    assert result.getpixel((center, 2)) == expected
    assert image.getpixel((center, 2)) == background
