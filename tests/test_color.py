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
