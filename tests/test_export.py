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
