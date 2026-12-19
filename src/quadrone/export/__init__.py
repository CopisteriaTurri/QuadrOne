"""Scrittura TIFF ZIP con pubblicazione atomica locale."""

import os
import tempfile
from collections.abc import Callable
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageCms


class ExportCancelled(Exception):
    """Esportazione annullata prima della pubblicazione."""


class TiffValidationError(ValueError):
    """TIFF non conforme o non decodificabile."""


def validate_tiff(
    path: str | os.PathLike[str], *, size: tuple[int, int], mode: str, profile: bytes
) -> None:
    """Riapre e decodifica il TIFF verificando il contratto di uscita."""
    if mode not in {"RGB", "L"}:
        raise ValueError("Modalità attesa RGB o L")
    try:
        with Image.open(path) as result:
            if result.format != "TIFF":
                raise TiffValidationError("Formato non valido: TIFF richiesto")
            tags = result.tag_v2
            samples = 3 if mode == "RGB" else 1
            bits = tags.get(258)
            if isinstance(bits, int):
                bits = (bits,)
            if (
                result.size != size
                or result.mode != mode
                or getattr(result, "n_frames", 1) != 1
                or tags.get(259) not in (8, 32946)
                or tags.get(262) != (2 if mode == "RGB" else 1)
                or tags.get(277, 1) != samples
                or bits != (8,) * samples
                or tags.get(338)
                or tags.get(296) != 2
                or tags.get(282) != 300
                or tags.get(283) != 300
                or tags.get(34675) != profile
            ):
                raise TiffValidationError(
                    "TIFF non conforme: tag, dimensioni o profilo errati"
                )
            result.load()
    except TiffValidationError:
        raise
    except (OSError, ValueError, SyntaxError, EOFError) as exc:
        raise TiffValidationError(
            "TIFF corrotto, troncato o non decodificabile"
        ) from exc


def write_tiff(
    image: Image.Image,
    destination: str | os.PathLike[str],
    *,
    cancelled: Callable[[], bool] | None = None,
) -> None:
    """Scrive RGB o L a 8 bit con ICC e 300 PPI; sostituisce atomicamente.

    La codifica Pillow opera in memoria e non è interrompibile durante save.
    Il file temporaneo è creato nella directory di destinazione e rimosso
    anche in caso di errore o annullamento.
    """
    if image.mode not in {"RGB", "L"} or min(image.size) <= 0:
        raise ValueError("Immagine RGB o L non vuota richiesta")
    profile = image.info.get("icc_profile")
    try:
        if not isinstance(profile, bytes):
            raise ValueError("Profilo ICC mancante")
        parsed = ImageCms.ImageCmsProfile(BytesIO(profile))
        expected = "RGB" if image.mode == "RGB" else "GRAY"
        if parsed.profile.xcolor_space.strip() != expected:
            raise ValueError("Profilo ICC incompatibile con i canali")
    except (OSError, TypeError, ImageCms.PyCMSError) as exc:
        raise ValueError("Profilo ICC non valido") from exc
    if cancelled and cancelled():
        raise ExportCancelled()
    path = Path(destination)
    fd, temporary = tempfile.mkstemp(
        prefix=".quadrone-", suffix=".tmp", dir=path.parent
    )
    try:
        with os.fdopen(fd, "w+b") as stream:
            image.save(
                stream,
                format="TIFF",
                compression="tiff_adobe_deflate",
                dpi=(300, 300),
                icc_profile=profile,
            )
            stream.flush()
            os.fsync(stream.fileno())
        validate_tiff(temporary, size=image.size, mode=image.mode, profile=profile)
        if cancelled and cancelled():
            raise ExportCancelled()
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
