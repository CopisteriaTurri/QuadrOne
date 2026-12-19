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


def test_fractional_graphic_boundary():
    step = 25.4 / 300
    g = Geometry(
        Rect(0, 0, 10 * step, 10 * step),
        Rect(step, step, 9 * step, 9 * step),
        Rect(step, step, 9 * step, 9 * step),
        Rect(0.5 * step, 0.5 * step, 9.5 * step, 9.5 * step),
        None,
        (),
    )
    with Image.new("L", (30, 30), 20) as source:
        with render(
            source,
            Transform(step, -10 * step, -10 * step, 0),
            g,
            reserve_mm=0,
            marks=False,
        ) as result:
            assert result.getpixel((0, 5)) == 255
            assert result.getpixel((1, 5)) == 20
            assert result.getpixel((9, 5)) == 20


def test_rotated_asymmetric_pixels():
    step = 25.4 / 300
    g = Geometry(
        Rect(0, 0, 4 * step, 4 * step),
        Rect(0, 0, 4 * step, 4 * step),
        Rect(0, 0, 4 * step, 4 * step),
        Rect(0, 0, 4 * step, 4 * step),
        None,
        (),
    )
    with Image.new("L", (4, 4)) as source:
        for y in range(4):
            for x in range(4):
                source.putpixel((x, y), 10 + 20 * x + 3 * y)
        with render(
            source, Transform(step, 4 * step, 0, 90), g, reserve_mm=0, marks=False
        ) as result:
            assert result.getpixel((0, 0)) == 19
            assert result.getpixel((3, 0)) == 10
            assert result.getpixel((0, 3)) == 79


def test_cancel_closes_temporary(monkeypatch):
    import importlib

    module = importlib.import_module("quadrone.imaging.render")
    original = Image.new
    created = []
    source = original("L", (40, 40), 30)

    def capture(*args, **kwargs):
        image = original(*args, **kwargs)
        created.append(image)
        return image

    monkeypatch.setattr(module.Image, "new", capture)
    rows = []
    with pytest.raises(RenderCancelled):
        render(
            source,
            Transform(0.1, 3, -1, 90),
            geometry(),
            reserve_mm=0,
            marks=False,
            progress=lambda a, b: rows.append(a),
            cancelled=lambda: len(rows) == 5,
        )
    with pytest.raises(ValueError, match="closed"):
        created[0].getpixel((0, 0))
    assert source.getpixel((0, 0)) == 30
    source.close()


def test_integrated_marks():
    from quadrone.core import Canvas, Sides
    from quadrone.core.geometry import geometry as make_geometry

    base = make_geometry(Canvas(10, 10), Sides(), margin_mm=12)
    g = Geometry(base.sheet, base.front, base.sides, Rect(0, 0, 0, 0), None, ())
    with Image.new("L", (80, 80), 100) as source:
        transform = Transform(1, -20, -20, 0)
        with render(source, transform, g, reserve_mm=0, marks=False) as plain:
            with render(source, transform, g, reserve_mm=0, marks=True) as marked:
                x = mm_to_px(g.front.x0)
                assert plain.getpixel((x, 0)) == 255
                assert marked.getpixel((x, 0)) < 255


@pytest.mark.parametrize("mode", ["L", "RGB"])
def test_sheet_at_native_resolution_matches_lanczos(mode):
    g = geometry()
    size = mm_to_px(g.sheet.width)
    transform = Transform(25.4 / 300)
    with Image.new(mode, (size, size)) as image:
        image.putdata([i % 251 for i in range(size * size)])
        rows = []
        with (
            render(
                image, transform, g, marks=False, progress=lambda n, _: rows.append(n)
            ) as direct,
            render(image, transform, g, sides={}, marks=False) as reference,
        ):
            assert direct.tobytes() == reference.tobytes()
            assert rows == list(range(1, size + 1))
        with pytest.raises(ValueError, match="riserva"):
            render(image, transform, g, reserve_mm=-1)
