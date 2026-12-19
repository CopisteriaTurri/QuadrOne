import pytest

from quadrone.core import Source
from quadrone.core.geometry import Rect
from quadrone.core.transform import fill, to_sheet, to_source


@pytest.mark.parametrize("angle", [0, 17, -17, 90, 180, 377])
@pytest.mark.parametrize("zoom", [1, 1.7])
@pytest.mark.parametrize("offset", [0, 10000, -10000])
def test_coverage_and_inverse(angle, zoom, offset):
    source = Source("sintetica", 1200, 800)
    front = Rect(40, 40, 440, 640)
    transform = fill(
        source,
        front,
        rotation_deg=angle,
        zoom=zoom,
        offset_x_mm=offset,
        offset_y_mm=-offset,
    )
    for x in (37, 443):
        for y in (37, 643):
            sx, sy = to_source(transform, x, y)
            assert -1e-9 <= sx <= 1200 + 1e-9
            assert -1e-9 <= sy <= 800 + 1e-9
    for point in [(0, 0), (0.5, 0.5), (600.5, 400.5), (1200, 800)]:
        assert to_source(transform, *to_sheet(transform, *point)) == pytest.approx(
            point, abs=1e-9
        )


def test_unrotated_scale():
    assert (
        fill(Source("sintetica", 1000, 2000), Rect(0, 0, 400, 600)).scale_mm_per_px
        == 0.406
    )


@pytest.mark.parametrize(
    "kwargs", [{"zoom": 0.5}, {"reserve_mm": -1}, {"rotation_deg": float("nan")}]
)
def test_invalid(kwargs):
    with pytest.raises(ValueError):
        fill(Source("sintetica", 100, 100), Rect(0, 0, 400, 600), **kwargs)
