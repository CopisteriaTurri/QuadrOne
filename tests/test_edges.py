"""Confronti pixel esatti su gradienti sintetici."""

import pytest
from PIL import Image

from quadrone.imaging.edges import extend_edges


@pytest.mark.parametrize("mode", ["RGB", "L"])
def test_gradient_nearest_pixel_and_front(mode):
    front = Image.new(mode, (3, 4))
    for y in range(4):
        for x in range(3):
            front.putpixel(
                (x, y), (x * 40, y * 50, 20) if mode == "RGB" else y * 50 + x
            )
    result = extend_edges(front, (2, 1, 4, 3))
    for y in range(result.height):
        for x in range(result.width):
            assert result.getpixel((x, y)) == front.getpixel(
                (min(2, max(0, x - 2)), min(3, max(0, y - 1)))
            )
    assert result.crop((2, 1, 5, 5)).tobytes() == front.tobytes()


def test_uniform_tints_and_independent_front():
    front = Image.new("RGB", (3, 4), (20, 40, 60))
    colors = dict(
        left=(255, 0, 0), right=(0, 255, 0), top=(0, 0, 255), bottom=(7, 8, 9)
    )
    result = extend_edges(front, (2, 1, 4, 3), tints=colors)
    for box, side in [
        ((0, 1, 2, 5), "left"),
        ((5, 1, 9, 5), "right"),
        ((0, 0, 9, 1), "top"),
        ((0, 5, 9, 8), "bottom"),
    ]:
        assert set(result.crop(box).getdata()) == {colors[side]}
    assert result.crop((2, 1, 5, 5)).tobytes() == front.tobytes()
    result.putpixel((2, 1), (0, 0, 0))
    assert front.getpixel((0, 0)) == (20, 40, 60)


@pytest.mark.parametrize(
    "kwargs",
    [
        dict(padding=(-1, 0, 0, 0)),
        dict(padding=(0, 0, 0, 0), tints={"left": (256, 0, 0)}),
        dict(padding=(0, 0, 0, 0), tints={"other": (0, 0, 0)}),
    ],
)
def test_invalid_options(kwargs):
    with pytest.raises(ValueError):
        extend_edges(Image.new("RGB", (2, 2)), **kwargs)


def test_nested_metadata_are_independent():
    front = Image.new("RGB", (2, 2))
    front.info = {"icc_profile": b"synthetic", "custom": {"labels": ["originale"]}}
    result = extend_edges(front, (1, 1, 1, 1))
    assert result.info == front.info
    result.info["custom"]["labels"].append("risultato")
    assert front.info["custom"]["labels"] == ["originale"]
    front.info["custom"]["labels"].append("fronte")
    assert result.info["custom"]["labels"] == ["originale", "risultato"]
