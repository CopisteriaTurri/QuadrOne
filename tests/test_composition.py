import pytest

from quadrone.core import Transform
from quadrone.core.geometry import Rect
from quadrone.imaging.composition import Border, compose_coordinates

FRONT = Rect(2, 2, 4, 4)
TRANSFORM = Transform(1, 0, 0, 0)


def sample(x, y, **kwargs):
    return compose_coordinates(TRANSFORM, (6, 6), FRONT, x, y, reserve_mm=0, **kwargs)


def test_originale_e_fallback():
    assert sample(1, 3) == (1, 3)
    assert sample(-1, 3) == (3, 3)
    assert sample(3, -1) == (3, 3)


def test_quattro_angoli_misti_e_fronte():
    sides = {
        "left": Border("solid", 10),
        "right": Border("solid", 20),
        "top": Border("solid", 30),
        "bottom": Border("solid", 40),
    }
    assert [sample(x, y, sides=sides) for x, y in [(1, 1), (5, 1), (1, 5), (5, 5)]] == [
        30,
        30,
        40,
        40,
    ]
    assert sample(1, 3, sides=sides) == 10
    assert sample(5, 3, sides=sides) == 20
    assert sample(3, 3, sides=sides) == (3, 3)


def test_override_locale_e_estensione():
    sides = {"left": Border("extend")}
    assert sample(-1, 3, sides=sides) == (2, 3)
    assert sample(5, 3, sides=sides) == sample(5, 3)
    assert sample(3, 3, sides=sides) == sample(3, 3)


def test_supporto_mancante_e_input_invalidi():
    with pytest.raises(ValueError):
        compose_coordinates(TRANSFORM, (1, 1), FRONT, 3, 3)
    with pytest.raises(ValueError):
        Border("solid", (1, 2))
    with pytest.raises(ValueError):
        sample(1, 3, sides={"bad": Border()})


def test_tinta_tupla_a_un_canale_rifiutata():
    with pytest.raises(ValueError):
        Border("solid", (42,))


def test_supporto_variabile_con_rotazione():
    from quadrone.core import Source
    from quadrone.core.transform import fill
    from quadrone.imaging.borders import border_coordinates, original_coordinates

    front = Rect(0, 0, 4, 4)
    transform = fill(Source("sintetica", 10, 10), front, rotation_deg=45, reserve_mm=0)
    points = [(-0.2, 0.1), (-0.2, 2)]
    originals = [original_coordinates(transform, (10, 10), *p) for p in points]
    assert originals[0] is None and originals[1] is not None
    for point, original in zip(points, originals, strict=True):
        expected = (
            original
            if original is not None
            else border_coordinates(transform, front, *point, reserve_mm=0)
        )
        assert (
            compose_coordinates(transform, (10, 10), front, *point, reserve_mm=0)
            == expected
        )


@pytest.mark.parametrize(
    ("transform", "front", "point", "side", "axis"),
    [
        (Transform(1, -8, 0, 0), Rect(0, 0, 2, 10), (3, 5), "right", 0),
        (Transform(1, 0, -8, 0), Rect(0, 0, 10, 2), (5, 3), "bottom", 1),
        (Transform(1, 0, -8, 90), Rect(-2, 0, 0, 2), (-1, 3), "bottom", 0),
        (Transform(1, 10, 0, 90), Rect(0, 0, 10, 10), (-1, 5), "left", 1),
    ],
)
def test_estensione_confine_semiaperto(transform, front, point, side, axis):
    result = compose_coordinates(
        transform, (10, 10), front, *point, reserve_mm=0, sides={side: Border("extend")}
    )
    assert 0 <= result[axis] < 10
    assert result[axis] == pytest.approx(10)


@pytest.mark.parametrize(
    ("transform", "front", "point", "side"),
    [
        (Transform(1, -8.001, 0, 0), Rect(0, 0, 2, 10), (3, 5), "right"),
        (Transform(1, 0, -8.001, 0), Rect(0, 0, 10, 2), (5, 3), "bottom"),
    ],
)
def test_estensione_non_nasconde_lacune(transform, front, point, side):
    with pytest.raises(ValueError, match="supporto"):
        compose_coordinates(
            transform,
            (10, 10),
            front,
            *point,
            reserve_mm=0,
            sides={side: Border("extend")},
        )
