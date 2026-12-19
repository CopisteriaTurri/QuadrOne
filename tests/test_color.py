"""Mire e profili sintetici per la conversione ICC."""

import struct

import pytest
from PIL import Image, ImageCms

from quadrone.color import ColorError, to_srgb
from quadrone.imaging import ImageReadError, open_image


def gamma_profile():
    """Variante sintetica del profilo sRGB con curva parametrica diversa."""
    data = bytearray(ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes())
    count = struct.unpack_from(">I", data, 128)[0]
    for index in range(count):
        tag, offset, _ = struct.unpack_from(">4sII", data, 132 + index * 12)
        if tag == b"rTRC":
            assert data[offset : offset + 4] == b"para"
            struct.pack_into(">i", data, offset + 12, round(1.8 * 65536))
            break
    else:
        raise AssertionError("Curva ICC non trovata")
    return bytes(data)


def test_profile_changes_pixels_and_survives_roundtrip(tmp_path):
    path = tmp_path / "mira.png"
    Image.new("RGB", (1, 1), (80, 120, 160)).save(path, icc_profile=gamma_profile())
    converted = open_image(path, working_srgb=True)
    Image.new("RGB", (1, 1), (80, 120, 160)).save(tmp_path / "senza.png")
    assumed = open_image(tmp_path / "senza.png", working_srgb=True)
    assert converted.image.getpixel((0, 0)) != assumed.image.getpixel((0, 0))
    assert assumed.warnings == ("Profilo assente: assunto sRGB",)
    saved = tmp_path / "uscita.tiff"
    converted.image.save(saved, icc_profile=converted.image.info["icc_profile"])
    with Image.open(saved) as reread:
        assert reread.info["icc_profile"] == converted.image.info["icc_profile"]
        again, _ = to_srgb(reread)
        assert list(again.get_flattened_data()) == list(
            converted.image.get_flattened_data()
        )


def test_alpha_converted_before_compositing(tmp_path):
    profile = gamma_profile()
    source = Image.new("RGBA", (1, 1), (80, 120, 160, 128))
    source.info["icc_profile"] = profile
    converted, _ = to_srgb(source)
    expected = Image.alpha_composite(
        Image.new("RGBA", (1, 1), "white"), converted
    ).convert("RGB")
    path = tmp_path / "alfa.png"
    source.save(path, icc_profile=profile)
    result = open_image(path, working_srgb=True)
    assert result.image.getpixel((0, 0)) == expected.getpixel((0, 0))
    assert "Trasparenza composta su bianco" in result.warnings


def test_bad_profile_and_uncharacterized_gray(tmp_path):
    source = Image.new("RGB", (1, 1))
    source.info["icc_profile"] = b"corrotto"
    with pytest.raises(ColorError, match="ICC"):
        to_srgb(source)
    path = tmp_path / "grigio.png"
    Image.new("L", (1, 1)).save(path)
    with pytest.raises(ImageReadError, match="Grigio"):
        open_image(path, working_srgb=True)


def gray_profile():
    """Profilo grigio sintetico dalla curva tonale del profilo sRGB generato."""
    data = bytearray(ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes())
    data[16:20] = b"GRAY"
    count = struct.unpack_from(">I", data, 128)[0]
    for index in range(count):
        offset = 132 + index * 12
        if data[offset : offset + 4] == b"rTRC":
            data[offset : offset + 4] = b"kTRC"
            return bytes(data)
    raise AssertionError("Curva ICC non trovata")


@pytest.mark.parametrize(
    "mode,transparent,opaque,profile",
    [
        ("RGB", (80, 120, 160), (10, 20, 30), gamma_profile()),
        ("L", 80, 10, gray_profile()),
    ],
)
def test_trns_preserved_directly_and_on_read(
    tmp_path, mode, transparent, opaque, profile
):
    image = Image.new(mode, (2, 1))
    image.putpixel((0, 0), transparent)
    image.putpixel((1, 0), opaque)
    image.info.update(transparency=transparent, icc_profile=profile)
    converted, _ = to_srgb(image)
    assert converted.mode == "RGBA"
    assert [converted.getpixel((x, 0))[3] for x in range(2)] == [0, 255]
    assert image.mode == mode
    assert image.info["transparency"] == transparent
    path = tmp_path / "trasparenza.png"
    image.save(path, transparency=transparent, icc_profile=profile)
    read = open_image(path, working_srgb=True)
    assert read.image.getpixel((0, 0)) == (255, 255, 255)
    assert read.image.getpixel((1, 0)) == converted.getpixel((1, 0))[:3]
    assert "Trasparenza composta su bianco" in read.warnings
