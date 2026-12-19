"""Scacchiera numerata sintetica: ogni coordinata identifica una casella."""

import pytest

from quadrone.core import Transform
from quadrone.core.geometry import Rect
from quadrone.imaging.borders import (
    border_coordinates,
    original_coordinates,
    reflect,
)


@pytest.mark.parametrize("reserve", [0, 3])
def test_numbered_checkerboard_and_double_corners(reserve):
    front = Rect(10, 10, 20, 20)
    transform = Transform(1, 0, 0, 0)
    low, high = 10 - reserve, 20 + reserve
    # Centri di caselle su tutti i lati e sui quattro angoli doppi.
    for x in (low - 0.5, low + 0.5, high - 0.5, high + 0.5):
        for y in (low - 0.5, low + 0.5, high - 0.5, high + 0.5):
            sx, sy = border_coordinates(transform, front, x, y, reserve_mm=reserve)
            expected_x = low + 0.5 if x < low + 1 else high - 0.5
            expected_y = low + 0.5 if y < low + 1 else high - 0.5
            assert (sx, sy) == (expected_x, expected_y)
    for edge in (low, high):
        assert reflect(edge - 1e-8, low, high) == pytest.approx(edge, abs=1e-7)
        assert reflect(edge + 1e-8, low, high) == pytest.approx(edge, abs=1e-7)


@pytest.mark.parametrize("reserve", [0, 3])
@pytest.mark.parametrize("rotated", [False, True])
def test_complete_numbered_checkerboard(reserve, rotated):
    # Ogni pixel ha un numero univoco: il confronto verifica le celle,
    # non soltanto la vicinanza delle coordinate alle linee di riflessione.
    cells = [[30 * y + x for x in range(30)] for y in range(30)]
    a = list(range(10 - reserve, 20 + reserve))
    row = a[::-1] + a + a[::-1]
    transform = Transform(1, 30, 0, 90) if rotated else Transform(1, 0, 0, 0)
    front = Rect(10, 10, 20, 20)
    for j, expected_y in enumerate(row):
        for i, expected_x in enumerate(row):
            x = i + 0.5 + 10 - reserve - len(a)
            y = j + 0.5 + 10 - reserve - len(a)
            sx, sy = border_coordinates(transform, front, x, y, reserve_mm=reserve)
            # Rotazione oraria 90°: (sx, sy) = (y, 30-x).
            ex, ey = (
                (expected_y, 29 - expected_x) if rotated else (expected_x, expected_y)
            )
            assert 0 <= sx < 30 and 0 <= sy < 30
            assert cells[int(sy)][int(sx)] == cells[ey][ex]


def test_partial_original_two_sides():
    transform = Transform(1, 10, 10, 0)
    assert original_coordinates(transform, (20, 20), 9, 15) is None
    assert original_coordinates(transform, (20, 20), 15, 9) is None
    assert original_coordinates(transform, (20, 20), 25, 15) == (15, 5)
    assert original_coordinates(transform, (20, 20), 15, 25) == (5, 15)


def test_repeated_reflection():
    assert reflect(-25, 0, 10) == 5
    assert reflect(45, 0, 10) == 5


@pytest.mark.parametrize("args", [(0, 1, 1), (float("nan"), 0, 1)])
def test_invalid_interval(args):
    with pytest.raises(ValueError):
        reflect(*args)
