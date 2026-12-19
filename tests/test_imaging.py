"""Mire sintetiche: numeri 1–6 in griglia, nessuna fotografia."""

import pytest
from PIL import Image, ImageCms

from quadrone.imaging import ImageReadError, open_image


@pytest.mark.parametrize("extension", ["png", "tiff", "jpg"])
@pytest.mark.parametrize("orientation", range(1, 9))
def test_orientation(tmp_path, extension, orientation):
    image = Image.new("RGB", (30, 20))
    for y in range(20):
        for x in range(30):
            value = (y // 10 * 3 + x // 10 + 1) * 30
            image.putpixel((x, y), (value,) * 3)
    exif = Image.Exif()
    exif[274] = orientation
    path = tmp_path / f"griglia.{extension}"
    image.save(path, exif=exif, quality=100)
    result = open_image(path)
    # Ordine dei centri delle celle, letto per righe dopo orientamento.
    expected = {
        1: [1, 2, 3, 4, 5, 6],
        2: [3, 2, 1, 6, 5, 4],
        3: [6, 5, 4, 3, 2, 1],
        4: [4, 5, 6, 1, 2, 3],
        5: [1, 4, 2, 5, 3, 6],
        6: [4, 1, 5, 2, 6, 3],
        7: [6, 3, 5, 2, 4, 1],
        8: [3, 6, 2, 5, 1, 4],
    }[orientation]
    actual = [
        round(result.image.getpixel((x, y))[0] / 30)
        for y in range(5, result.image.height, 10)
        for x in range(5, result.image.width, 10)
    ]
    assert actual == expected
    assert result.original_size == (30, 20)
    assert result.image.size == ((20, 30) if orientation >= 5 else (30, 20))
    assert result.image.getexif().get(274) is None


@pytest.mark.parametrize("extension", ["png", "tiff", "jpg"])
def test_icc(tmp_path, extension):
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    path = tmp_path / f"primari.{extension}"
    Image.new("RGB", (4, 4), "red").save(path, icc_profile=profile)
    result = open_image(path)
    assert result.icc_profile == profile
    assert result.image.info["icc_profile"] == profile
    assert not result.warnings


@pytest.mark.parametrize("mode", ["RGBA", "LA", "P"])
def test_alpha(tmp_path, mode):
    image = Image.new("RGBA", (3, 1))
    image.putdata([(255, 0, 0, 0), (0, 0, 0, 128), (0, 0, 0, 255)])
    image = image.convert(mode)
    path = tmp_path / "trasparenza.png"
    image.save(path)
    result = open_image(path)
    assert result.image.convert("RGB").getpixel((0, 0)) == (255, 255, 255)
    assert result.image.mode in {"RGB", "L"}
    assert "Trasparenza composta su bianco" in result.warnings


def test_errors(tmp_path):
    path = tmp_path / "corrotto.png"
    path.write_bytes(b"non immagine")
    with pytest.raises(ImageReadError):
        open_image(path)
    Image.new("RGB", (4, 4)).save(path, icc_profile=b"corrotto")
    with pytest.raises(ImageReadError, match="ICC"):
        open_image(path)
    Image.new("CMYK", (4, 4)).save(tmp_path / "ambiguo.tiff")
    with pytest.raises(ImageReadError, match="Modalità"):
        open_image(tmp_path / "ambiguo.tiff")


def test_gray_transparency(tmp_path):
    path = tmp_path / "grigio.png"
    image = Image.new("L", (2, 1), 0)
    image.putpixel((1, 0), 80)
    image.save(path, transparency=0)
    result = open_image(path)
    assert result.image.mode == "L"
    assert list(result.image.getdata()) == [255, 80]


def test_high_depth_tiff(tmp_path):
    path = tmp_path / "profondo.tiff"
    Image.new("I;16", (3, 2), 1024).save(path)
    with pytest.raises(ImageReadError, match="Profondità"):
        open_image(path)
