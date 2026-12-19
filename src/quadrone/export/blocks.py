"""TIFF Deflate a strisce, senza un composito integrale in memoria."""

import os
import struct
import sys
import tempfile
import zlib
from io import BytesIO
from pathlib import Path

from PIL import ImageCms

from quadrone.export import _MAX_EXPORT_PIXELS, ExportCancelled, TiffValidationError


def _check(cancelled):
    if cancelled and cancelled():
        raise ExportCancelled()


def write_blocks(blocks, destination, *, size, mode, profile, cancelled=None):
    """Consuma strisce RGB/L ordinate, verifica ogni byte e pubblica atomicamente."""
    width, height = size
    if (
        mode not in {"RGB", "L"}
        or min(size) <= 0
        or width * height > _MAX_EXPORT_PIXELS
    ):
        raise ValueError("Formato oltre i limiti TIFF")
    parsed = ImageCms.ImageCmsProfile(BytesIO(profile))
    if parsed.profile.xcolor_space.strip() != ("RGB" if mode == "RGB" else "GRAY"):
        raise ValueError("Profilo incompatibile")
    _check(cancelled)
    path = Path(destination)
    fd, temporary = tempfile.mkstemp(
        prefix=".quadrone-", suffix=".tmp", dir=path.parent
    )
    offsets, counts = [], []
    rows = 0
    rows_per_strip = None
    try:
        with os.fdopen(fd, "w+b") as stream:
            stream.write(b"II\x2a\x00" + bytes(4))
            for block in blocks:
                _check(cancelled)
                if (
                    block.mode != mode
                    or block.width != width
                    or not 0 < block.height <= 256
                ):
                    raise ValueError("Blocco incompatibile")
                if rows_per_strip is None:
                    rows_per_strip = block.height
                if block.height != rows_per_strip and rows + block.height != height:
                    raise ValueError("Striscia parziale non finale")
                rows += block.height
                if rows > height:
                    raise ValueError("Troppe righe")
                data = zlib.compress(block.tobytes())
                offsets.append(stream.tell())
                counts.append(len(data))
                stream.write(data)
            if rows != height:
                raise ValueError("Righe mancanti")
            # IFD e valori esterni vengono scritti dopo i dati compressi.
            channels = 3 if mode == "RGB" else 1
            entries = [
                (256, 4, (width,)),
                (257, 4, (height,)),
                (258, 3, (8,) * channels),
                (259, 3, (8,)),
                (262, 3, (2 if channels == 3 else 1,)),
                (273, 4, offsets),
                (277, 3, (channels,)),
                (278, 4, (rows_per_strip,)),
                (279, 4, counts),
                (282, 5, (300, 1)),
                (283, 5, (300, 1)),
                (284, 3, (1,)),
                (296, 3, (2,)),
                (34675, 7, profile),
            ]
            if stream.tell() % 2:
                stream.write(b"\x00")
            start = stream.tell()
            external = start + 2 + 12 * len(entries) + 4
            directory = bytearray(struct.pack("<H", len(entries)))
            payload = bytearray()
            for tag, kind, value in entries:
                if kind == 7:
                    raw, count = value, len(value)
                else:
                    raw = struct.pack(
                        "<" + ("H" if kind == 3 else "I") * len(value), *value
                    )
                    count = 1 if kind == 5 else len(value)
                directory.extend(struct.pack("<HHI", tag, kind, count))
                if len(raw) <= 4:
                    directory.extend(raw.ljust(4, b"\x00"))
                else:
                    if len(payload) % 2:
                        payload.append(0)
                    directory.extend(struct.pack("<I", external + len(payload)))
                    payload.extend(raw)
            stream.write(directory + bytes(4) + payload)
            stream.seek(4)
            stream.write(struct.pack("<I", start))
            stream.flush()
            os.fsync(stream.fileno())
        close = getattr(blocks, "close", None)
        blocks = ()
        if close:
            close()
        validate_blocks(
            temporary, size=size, mode=mode, profile=profile, cancelled=cancelled
        )
        _check(cancelled)
        os.replace(temporary, path)
    finally:
        active_error = sys.exc_info()[0] is not None
        try:
            close = getattr(blocks, "close", None)
            if close:
                try:
                    close()
                except BaseException:
                    if not active_error:
                        raise
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)


def validate_blocks(path, *, size, mode, profile, cancelled=None):
    """Verifica tag e decodifica tutte le strisce con memoria limitata."""
    from PIL import TiffImagePlugin

    try:
        with open(path, "rb") as stream:
            header = stream.read(8)
            if header[:4] != b"II\x2a\x00":
                raise ValueError("Header TIFF errato")
            directory = TiffImagePlugin.ImageFileDirectory_v2(header)
            stream.seek(struct.unpack("<I", header[4:])[0])
            directory.load(stream)
            channels = 3 if mode == "RGB" else 1
            expected = {
                256: size[0],
                257: size[1],
                258: (8,) * channels,
                259: 8,
                262: 2 if channels == 3 else 1,
                277: channels,
                282: 300,
                283: 300,
                284: 1,
                296: 2,
                34675: profile,
            }
            if (
                any(directory.get(k) != v for k, v in expected.items())
                or directory.next
            ):
                raise ValueError("Tag TIFF errati")
            strip_rows = directory[278]
            offsets, counts = directory[273], directory[279]
            if (
                not 0 < strip_rows <= 256
                or len(offsets) != (size[1] + strip_rows - 1) // strip_rows
                or len(offsets) != len(counts)
            ):
                raise ValueError("Strisce TIFF errate")
            for i, (offset, count) in enumerate(zip(offsets, counts, strict=True)):
                _check(cancelled)
                expected_size = (
                    size[0] * min(strip_rows, size[1] - i * strip_rows) * channels
                )
                if count <= 0 or count > expected_size + expected_size // 1000 + 64:
                    raise ValueError("Dimensione compressa fuori limite")
                stream.seek(offset)
                decoder = zlib.decompressobj()
                raw = decoder.decompress(stream.read(count), expected_size + 1)
                if (
                    len(raw) != expected_size
                    or not decoder.eof
                    or decoder.unused_data
                    or decoder.unconsumed_tail
                ):
                    raise ValueError("Dati TIFF corrotti")
    except (OSError, ValueError, KeyError, struct.error, zlib.error) as exc:
        raise TiffValidationError("TIFF a strisce non conforme") from exc


def export_sheet(
    image,
    transform,
    geometry,
    destination,
    *,
    gray=False,
    progress=None,
    cancelled=None,
    **render_options,
):
    """Renderizza e converte ICC a blocchi; pubblica solo dopo verifica completa.

    La sorgente resta posseduta dal chiamante. RGB deve essere nello spazio
    sRGB per la conversione grigia, come richiesto da color.to_gray.
    """
    from quadrone.color import provisional_gray_profile, to_gray
    from quadrone.core.geometry import mm_to_px
    from quadrone.imaging.render import RenderCancelled, render_blocks

    def blocks():
        from contextlib import closing

        with closing(
            render_blocks(
                image,
                transform,
                geometry,
                progress=progress,
                cancelled=cancelled,
                **render_options,
            )
        ) as rendered:
            try:
                for block in rendered:
                    if gray:
                        converted = to_gray(block)
                        try:
                            yield converted
                        finally:
                            converted.close()
                    else:
                        yield block
            except RenderCancelled as exc:
                raise ExportCancelled() from exc

    write_blocks(
        blocks(),
        destination,
        size=(mm_to_px(geometry.sheet.width), mm_to_px(geometry.sheet.height)),
        mode="L" if gray else image.mode,
        profile=provisional_gray_profile() if gray else image.info.get("icc_profile"),
        cancelled=cancelled,
    )
