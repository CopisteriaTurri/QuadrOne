"""Esportazione TIFF su dati sintetici."""

import pytest
from PIL import Image

from quadrone.color import to_gray, to_srgb
from quadrone.export import ExportCancelled, write_tiff


def test_tiff_independent_decoder(tmp_path):
    tifffile = pytest.importorskip("tifffile")
    source = Image.new("RGB", (7, 5))
    source.putdata([(x * 7, y * 13, (x + y) * 11) for y in range(5) for x in range(7)])
    rgb, _ = to_srgb(source)
    for image in (rgb, to_gray(rgb)):
        path = tmp_path / f"{image.mode}.tif"
        write_tiff(image, path)
        with tifffile.TiffFile(path) as tif:
            page = tif.pages[0]
            assert page.asarray().tobytes() == image.tobytes()
            assert page.tags["Compression"].value == 8
            assert page.tags["XResolution"].value == (300, 1)
            assert page.tags["YResolution"].value == (300, 1)
            assert page.tags["ResolutionUnit"].value == 2
            assert page.tags[34675].value == image.info["icc_profile"]
            assert page.samplesperpixel == len(image.getbands())
            assert page.photometric == (2 if image.mode == "RGB" else 1)
            assert not page.extrasamples


def test_cancel_and_write_failure_leave_destination_untouched(tmp_path, monkeypatch):
    image, _ = to_srgb(Image.new("RGB", (2, 2)))
    path = tmp_path / "out.tif"
    path.write_bytes(b"precedente")
    checks = iter((False, True))
    with pytest.raises(ExportCancelled):
        write_tiff(image, path, cancelled=lambda: next(checks))
    assert path.read_bytes() == b"precedente"

    def fail(*args, **kwargs):
        raise OSError("disco simulato")

    monkeypatch.setattr(image, "save", fail)
    with pytest.raises(OSError):
        write_tiff(image, path)
    assert path.read_bytes() == b"precedente"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["out.tif"]


def test_validation_rejects_wrong_mode_dpi_and_truncation(tmp_path):
    from quadrone.export import TiffValidationError, validate_tiff

    image, _ = to_srgb(Image.new("RGB", (40, 40), "gray"))
    profile = image.info["icc_profile"]
    path = tmp_path / "sample.tif"
    write_tiff(image, path)
    with pytest.raises(TiffValidationError):
        validate_tiff(path, size=image.size, mode="L", profile=profile)
    image.save(
        path, compression="tiff_adobe_deflate", dpi=(72, 72), icc_profile=profile
    )
    with pytest.raises(TiffValidationError):
        validate_tiff(path, size=image.size, mode="RGB", profile=profile)
    write_tiff(image, path)
    path.write_bytes(path.read_bytes()[:100])
    with pytest.raises(TiffValidationError):
        validate_tiff(path, size=image.size, mode="RGB", profile=profile)


def test_validation_failure_preserves_destination(tmp_path, monkeypatch):
    import quadrone.export as export

    image, _ = to_srgb(Image.new("RGB", (2, 2)))
    path = tmp_path / "out.tif"
    path.write_bytes(b"precedente")

    def fail(*args, **kwargs):
        raise export.TiffValidationError("errore simulato")

    monkeypatch.setattr(export, "validate_tiff", fail)
    with pytest.raises(export.TiffValidationError):
        write_tiff(image, path)
    assert path.read_bytes() == b"precedente"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["out.tif"]


def test_validation_rejects_alpha(tmp_path):
    from quadrone.export import TiffValidationError, validate_tiff

    image, _ = to_srgb(Image.new("RGB", (4, 4)))
    path = tmp_path / "alpha.tif"
    image.convert("RGBA").save(
        path,
        compression="tiff_adobe_deflate",
        dpi=(300, 300),
        icc_profile=image.info["icc_profile"],
    )
    with pytest.raises(TiffValidationError):
        validate_tiff(
            path, size=image.size, mode="RGB", profile=image.info["icc_profile"]
        )


def test_validation_rejects_png(tmp_path):
    from quadrone.export import TiffValidationError, validate_tiff

    image, _ = to_srgb(Image.new("RGB", (4, 4)))
    path = tmp_path / "sample.png"
    image.save(path)
    with pytest.raises(TiffValidationError, match="TIFF richiesto"):
        validate_tiff(
            path, size=image.size, mode="RGB", profile=image.info["icc_profile"]
        )


def test_validation_rejects_truncated_strip_with_intact_tags(tmp_path):
    tifffile = pytest.importorskip("tifffile")
    np = pytest.importorskip("numpy")
    from quadrone.export import TiffValidationError, validate_tiff

    image, _ = to_srgb(Image.new("RGB", (32, 32)))
    profile = image.info["icc_profile"]
    path = tmp_path / "strip.tif"
    tifffile.imwrite(
        path,
        np.zeros((32, 32, 3), dtype=np.uint8),
        photometric="rgb",
        compression="deflate",
        resolution=(300, 300),
        resolutionunit="INCH",
        extratags=[(34675, "B", len(profile), profile, False)],
    )
    validate_tiff(path, size=image.size, mode="RGB", profile=profile)
    with tifffile.TiffFile(path) as tif:
        offset = tif.pages[0].dataoffsets[0]
        count = tif.pages[0].databytecounts[0]
    path.write_bytes(path.read_bytes()[: offset + count // 2])
    with Image.open(path) as result:
        assert result.tag_v2[34675] == profile
        assert result.tag_v2[259] in (8, 32946)
    with pytest.raises(TiffValidationError, match="decodificabile"):
        validate_tiff(path, size=image.size, mode="RGB", profile=profile)


def test_large_tiff_validation_is_isolated(tmp_path, monkeypatch):
    from quadrone.export import TiffValidationError, validate_tiff

    image, _ = to_srgb(Image.new("RGB", (7, 5)))
    path = tmp_path / "large.tif"
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 10)
    write_tiff(image, path)
    assert Image.MAX_IMAGE_PIXELS == 10
    with pytest.raises(TiffValidationError, match="non conforme"):
        validate_tiff(path, size=image.size, mode="RGB", profile=b"wrong")
    with pytest.raises(TiffValidationError, match="massimo"):
        validate_tiff(path, size=(20000, 20000), mode="RGB", profile=b"wrong")


def test_large_validator_ignores_current_directory(tmp_path, monkeypatch):
    image, _ = to_srgb(Image.new("RGB", (7, 5)))
    # Un package omonimo nella directory corrente non deve essere importato.
    package = tmp_path / "quadrone"
    package.mkdir()
    (package / "__init__.py").write_text("raise RuntimeError('shadow package')")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 10)
    write_tiff(image, tmp_path / "isolated.tif")
    image.close()
