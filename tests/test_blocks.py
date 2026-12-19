import pytest
from PIL import Image

from quadrone.color import provisional_gray_profile, to_gray, to_srgb
from quadrone.core import Canvas, Transform
from quadrone.core.geometry import Geometry, Rect, geometry, mm_to_px
from quadrone.export import ExportCancelled
from quadrone.export.blocks import write_blocks
from quadrone.imaging.render import render, render_blocks


@pytest.mark.parametrize("angle", [0, 17, 90])
@pytest.mark.parametrize("mode", ["RGB", "L"])
def test_blocks_equal_reference(tmp_path, angle, mode):
    g = (
        geometry(Canvas(2, 3))
        if angle == 0
        else Geometry(
            Rect(0, 0, 4, 4),
            Rect(1, 1, 3, 3),
            Rect(0.5, 0.5, 3.5, 3.5),
            Rect(0.2, 0.2, 3.8, 3.8),
            None,
            (),
        )
    )
    size = tuple(mm_to_px(v) for v in (g.sheet.width, g.sheet.height))
    with Image.new("RGB", size) as source:
        for y in range(source.height):
            for x in range(source.width):
                source.putpixel((x, y), (x % 256, y % 256, (x * 7 + y) % 256))
        image, _ = to_srgb(source)
    t = Transform(25.4 / 300, 4 if angle == 90 else 0, 0, angle)
    with image, render(image, t, g, marks=angle == 0, reserve_mm=0) as reference:
        if mode == "L":
            ref = to_gray(reference)
        else:
            ref = reference.copy()

        def blocks():
            for block in render_blocks(image, t, g, marks=angle == 0, reserve_mm=0):
                if mode == "L":
                    gray = to_gray(block)
                    try:
                        yield gray
                    finally:
                        gray.close()
                else:
                    yield block

        output = tmp_path / "sintetico.tif"
        write_blocks(
            blocks(),
            output,
            size=size,
            mode=mode,
            profile=provisional_gray_profile()
            if mode == "L"
            else image.info["icc_profile"],
        )
        with ref, Image.open(output) as actual:
            assert actual.tobytes() == ref.tobytes()
            assert actual.info["icc_profile"] == ref.info["icc_profile"]


def test_cancel_and_failure_preserve_destination(tmp_path):
    destination = tmp_path / "sintetico.tif"
    destination.write_bytes(b"precedente")
    with Image.new("RGB", (10, 10)) as source:
        image, _ = to_srgb(source)
    with image:
        with pytest.raises(ExportCancelled):
            write_blocks(
                iter([image]),
                destination,
                size=image.size,
                mode="RGB",
                profile=image.info["icc_profile"],
                cancelled=lambda: True,
            )
        with pytest.raises(ValueError):
            write_blocks(
                iter([]),
                destination,
                size=image.size,
                mode="RGB",
                profile=image.info["icc_profile"],
            )
    assert destination.read_bytes() == b"precedente"
    assert list(tmp_path.iterdir()) == [destination]


def test_corruption_and_cancel_during_encoding(tmp_path):
    from quadrone.export import TiffValidationError
    from quadrone.export.blocks import validate_blocks

    destination = tmp_path / "sintetico.tif"
    with Image.new("RGB", (10, 10)) as source:
        image, _ = to_srgb(source)
    with image:
        profile = image.info["icc_profile"]

        def interrupted():
            yield image
            raise OSError("Guasto sintetico")

        with pytest.raises(OSError):
            write_blocks(
                interrupted(), destination, size=(10, 20), mode="RGB", profile=profile
            )
        assert not list(tmp_path.iterdir())

        def cancelled_blocks():
            yield image
            yield image

        calls = []

        def cancelled():
            calls.append(True)
            return len(calls) >= 3

        with pytest.raises(ExportCancelled):
            write_blocks(
                cancelled_blocks(),
                destination,
                size=(10, 20),
                mode="RGB",
                profile=profile,
                cancelled=cancelled,
            )
        assert not list(tmp_path.iterdir())
        write_blocks(
            iter([image]), destination, size=image.size, mode="RGB", profile=profile
        )
        raw = bytearray(destination.read_bytes())
        raw[10] ^= 255
        destination.write_bytes(raw)
        with pytest.raises(TiffValidationError):
            validate_blocks(destination, size=image.size, mode="RGB", profile=profile)


def test_progress_and_render_cancel():
    from quadrone.imaging.render import RenderCancelled

    g = geometry(Canvas(2, 3))
    size = tuple(mm_to_px(v) for v in (g.sheet.width, g.sheet.height))
    rows = []
    with Image.new("RGB", size) as source:
        blocks = render_blocks(
            source,
            Transform(25.4 / 300),
            g,
            progress=lambda a, b: rows.append((a, b)),
            cancelled=lambda: len(rows) >= 257,
        )
        first = next(blocks)
        assert first.height == 256
        with pytest.raises(RenderCancelled):
            next(blocks)
        assert rows[-1] == (257, size[1])
        assert source.getpixel((0, 0)) == (0, 0, 0)


@pytest.mark.parametrize("gray", [False, True])
def test_export_sheet_single_partial_block(tmp_path, gray):
    from quadrone.export.blocks import export_sheet

    g = Geometry(
        Rect(0, 0, 4, 4),
        Rect(1, 1, 3, 3),
        Rect(0.5, 0.5, 3.5, 3.5),
        Rect(0.2, 0.2, 3.8, 3.8),
        None,
        (),
    )
    with Image.new("RGB", (48, 48), (35, 79, 130)) as source:
        image, _ = to_srgb(source)
    with image:
        output = tmp_path / "sintetico.tif"
        export_sheet(
            image,
            Transform(25.4 / 300),
            g,
            output,
            gray=gray,
            marks=False,
            reserve_mm=0,
        )
        with Image.open(output) as actual:
            actual.load()
            assert actual.mode == ("L" if gray else "RGB")
            assert actual.size == (47, 47)


def test_tiff_directory_and_external_values_are_word_aligned(tmp_path):
    import struct
    import zlib

    destination = tmp_path / "sintetico.tif"
    with Image.new("RGB", (1, 1), (0, 0, 0)) as source:
        image, _ = to_srgb(source)
    with image:
        # Il primo IFD sarebbe dispari senza padding.
        assert len(zlib.compress(image.tobytes())) % 2 == 1
        write_blocks(
            iter([image]),
            destination,
            size=image.size,
            mode="RGB",
            profile=image.info["icc_profile"],
        )
        raw = destination.read_bytes()
        offset = struct.unpack_from("<I", raw, 4)[0]
        assert offset % 2 == 0
        count = struct.unpack_from("<H", raw, offset)[0]
        widths = {3: 2, 4: 4, 5: 8, 7: 1}
        for index in range(count):
            _, kind, length, value = struct.unpack_from(
                "<HHII", raw, offset + 2 + 12 * index
            )
            if widths[kind] * length > 4:
                assert value % 2 == 0
        with Image.open(destination) as actual:
            assert actual.tobytes() == image.tobytes()


def test_overlapping_marks_preserve_original_samples():
    from quadrone.imaging.marks import draw_marks

    g = geometry(Canvas(0.1, 3))
    size = tuple(mm_to_px(v) for v in (g.sheet.width, g.sheet.height))
    with Image.new("RGB", size, "white") as image:
        expected = draw_marks(image, g)
        actual = draw_marks(image, g, _in_place=True)
        assert actual.getpixel((472, 2)) == (148, 148, 148)
        assert actual.tobytes() == expected.tobytes()
        expected.close()


def test_close_failure_preserves_error_and_destination(tmp_path):
    class Broken:
        def __iter__(self):
            raise ValueError("iterazione")

        def close(self):
            raise RuntimeError("chiusura")

    output = tmp_path / "sintetico.tif"
    output.write_bytes(b"precedente")
    with pytest.raises(ValueError, match="iterazione"):
        write_blocks(
            Broken(), output, size=(1, 1), mode="L", profile=provisional_gray_profile()
        )
    assert output.read_bytes() == b"precedente"
    assert list(tmp_path.iterdir()) == [output]


def test_render_blocks_closes_retained_buffers():
    g = geometry(Canvas(2, 3))
    size = tuple(mm_to_px(v) for v in (g.sheet.width, g.sheet.height))
    with Image.new("RGB", size) as source:
        blocks = render_blocks(source, Transform(25.4 / 300), g)
        first = next(blocks)
        second = next(blocks)
        with pytest.raises(ValueError):
            first.getpixel((0, 0))
        blocks.close()
        with pytest.raises(ValueError):
            second.getpixel((0, 0))
