from dataclasses import FrozenInstanceError, replace

import pytest

from quadrone.core import Source, Transform
from quadrone.core.geometry import Rect
from quadrone.core.quality import quality
from quadrone.core.transform import fill


def test_acceptance_square_on_40x60():
    transform = fill(
        Source("synthetic", 1024, 1024), Rect(0, 0, 400, 600), reserve_mm=0
    )
    result = quality(transform)
    assert result.effective_ppi == pytest.approx(43.3493333333)
    assert result.enlargement == pytest.approx(6.9205216535)


@pytest.mark.parametrize("rotation", [0, 37, 90])
def test_zoom_halves_ppi(rotation):
    source = Source("synthetic-oriented", 1024, 768)
    front = Rect(40, 40, 440, 640)
    first = quality(fill(source, front, rotation_deg=rotation))
    second = quality(fill(source, front, rotation_deg=rotation, zoom=2))
    assert second.effective_ppi == pytest.approx(first.effective_ppi / 2)
    assert second.enlargement == pytest.approx(first.enlargement * 2)


def test_only_physical_scale_matters():
    transform = Transform(25.4 / 300)
    result = quality(transform)
    assert result.effective_ppi == pytest.approx(300)
    assert result.enlargement == pytest.approx(1)
    assert quality(replace(transform, x_mm=100, y_mm=-50, rotation_deg=73)) == result
    with pytest.raises(FrozenInstanceError):
        result.effective_ppi = 72
