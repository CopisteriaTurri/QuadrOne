import pytest
from PIL import Image

from quadrone.core import Transform
from quadrone.imaging.resample import resample


def test_blocchi_linee_sottili_ruotate():
    image = Image.new("L", (24, 24), 255)
    for i in range(24):
        image.putpixel((i, i), 0)
        image.putpixel((12, i), 0)
    transform = Transform(0.13, 0.7, -0.2, 17)
    whole = resample(image, transform, (0, 0, 30, 25))
    blocks = Image.new("L", whole.size)
    for y0, y1 in [(0, 11), (11, 25)]:
        for x0, x1 in [(0, 13), (13, 30)]:
            blocks.paste(resample(image, transform, (x0, y0, x1, y1)), (x0, y0))
    assert list(whole.get_flattened_data()) == list(blocks.get_flattened_data())


@pytest.mark.parametrize("factor", [0.5, 1, 2])
def test_riduzione_e_ingrandimento_costante(factor):
    image = Image.new("RGB", (12, 12), (31, 127, 231))
    result = resample(image, Transform(25.4 / 300 * factor), (0, 0, 8, 8))
    assert set(result.get_flattened_data()) == {(31, 127, 231)}


def test_identita_preserva_pixel():
    image = Image.new("L", (5, 5))
    image.putdata(range(25))
    result = resample(image, Transform(25.4 / 300), (0, 0, 5, 5))
    assert list(result.get_flattened_data()) == list(image.get_flattened_data())


def test_riduzione_attenua_scacchiera():
    image = Image.new("L", (32, 32))
    for y in range(32):
        for x in range(32):
            image.putpixel((x, y), 255 if (x + y) % 2 else 0)
    result = resample(image, Transform(25.4 / 1200), (2, 2, 6, 6))
    assert all(120 <= value <= 135 for value in result.get_flattened_data())


def test_ingrandimento_usa_sorgente_senza_ricampionamento_intermedio():
    image = Image.new("L", (4, 1))
    image.putdata([0, 0, 255, 255])
    result = resample(image, Transform(25.4 / 150), (0, 0, 8, 1))
    assert list(result.get_flattened_data()) == [8, 0, 0, 54, 201, 255, 255, 247]
