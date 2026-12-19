"""Lettura di sorgenti raster senza dipendenze dalla GUI."""

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageCms, ImageOps

from quadrone.color import ColorError, to_srgb


class ImageReadError(ValueError):
    """Sorgente non decodificabile o interpretazione ambigua."""


@dataclass(frozen=True)
class OpenedImage:
    """Pixel orientati e indipendenti dal file; ICC originale nel campo dedicato."""

    image: Image.Image
    original_size: tuple[int, int]
    icc_profile: bytes | None
    warnings: tuple[str, ...]


def open_image(path: str | Path, *, working_srgb: bool = False) -> OpenedImage:
    """Aprire JPEG, PNG o TIFF, applicare EXIF e comporre alfa su bianco.

    Accetta RGB, grigio e palette. Rifiuta immagini multiframe e modalità
    ambigue e TIFF ad alta profondità. Con working_srgb converte prima di
    comporre alfa; il profilo dei pixel è in image.info["icc_profile"].
    """
    try:
        with Image.open(path) as source:
            if source.format not in {"JPEG", "PNG", "TIFF"}:
                raise ImageReadError("Formato non supportato: usare JPEG, PNG o TIFF")
            if getattr(source, "n_frames", 1) != 1:
                raise ImageReadError("Immagine multipagina o animata non supportata")
            if source.format == "TIFF" and any(
                bit != 8 for bit in source.tag_v2.get(258, (8,))
            ):
                raise ImageReadError("Profondità TIFF non supportata")
            if source.format == "PNG":
                # IHDR conserva la profondità che Pillow può ridurre a 8 bit.
                position = source.fp.tell()
                source.fp.seek(24)
                depth = source.fp.read(1)
                source.fp.seek(position)
                if depth == b"\x10":
                    raise ImageReadError("Profondità PNG non supportata")
            original_size = (
                (source.tag_v2[256], source.tag_v2[257])
                if source.format == "TIFF"
                else source.size
            )
            profile = source.info.get("icc_profile")
            if "icc_profile" in source.info and profile is None:
                raise ImageReadError("Profilo ICC corrotto o incompleto")
            warnings = []
            if profile is not None:
                try:
                    parsed = ImageCms.ImageCmsProfile(BytesIO(profile))
                    space = parsed.profile.xcolor_space.strip()
                except Exception as exc:
                    raise ImageReadError("Profilo ICC corrotto") from exc
                expected = "GRAY" if source.mode in {"L", "LA"} else "RGB"
                if space != expected:
                    raise ImageReadError("Profilo ICC incompatibile con i canali")
            elif source.mode in {"RGB", "RGBA", "P"}:
                warnings.append("Profilo assente: assunto sRGB")
            else:
                warnings.append("Profilo assente: grigio non caratterizzato")
            if source.mode not in {"RGB", "RGBA", "L", "LA", "P"}:
                raise ImageReadError("Modalità o profondità non supportata")
            orientation = source.getexif().get(274, 1)
            if orientation not in range(1, 9):
                raise ImageReadError("Orientamento EXIF non valido")
            source.load()
            oriented = ImageOps.exif_transpose(source)
            if working_srgb:
                if oriented.mode == "P":
                    oriented = oriented.convert(
                        "RGBA" if "transparency" in source.info else "RGB"
                    )
                if "transparency" in source.info and oriented.mode in {"RGB", "L"}:
                    alpha = oriented.convert("RGBA").getchannel("A")
                    oriented.putalpha(alpha)
                if profile is not None:
                    oriented.info["icc_profile"] = profile
                else:
                    oriented.info.pop("icc_profile", None)
                try:
                    oriented, color_warnings = to_srgb(oriented)
                except ColorError as exc:
                    raise ImageReadError(str(exc)) from exc
                warnings = list(color_warnings)
            if oriented.mode in {"RGBA", "LA"} or "transparency" in source.info:
                rgba = oriented.convert("RGBA")
                white = Image.new("RGBA", rgba.size, "white")
                image = Image.alpha_composite(white, rgba).convert(
                    "L" if oriented.mode in {"L", "LA"} else "RGB"
                )
                warnings.append("Trasparenza composta su bianco")
            else:
                image = (
                    oriented.convert("RGB") if oriented.mode == "P" else oriented.copy()
                )
            image.info.clear()
            if working_srgb:
                image.info["icc_profile"] = oriented.info["icc_profile"]
            elif profile is not None:
                image.info["icc_profile"] = profile
            return OpenedImage(image, original_size, profile, tuple(warnings))
    except ImageReadError:
        raise
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise ImageReadError(
            "Impossibile leggere l'immagine: file corrotto o non valido"
        ) from exc
