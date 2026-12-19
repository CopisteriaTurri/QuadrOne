"""Conversione esplicita di immagini a 8 bit nello spazio di lavoro sRGB."""

from io import BytesIO

from PIL import Image, ImageCms

_generated_profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
# LittleCMS inserisce la data di creazione: fissarla rende stabile il profilo.
_SRGB_BYTES = (
    _generated_profile[:24]
    + bytes.fromhex("07d000010001000000000000")
    + _generated_profile[36:]
)
_SRGB_PROFILE = ImageCms.ImageCmsProfile(BytesIO(_SRGB_BYTES))


class ColorError(ValueError):
    """Profilo mancante, invalido o incompatibile con i pixel."""


def to_srgb(image: Image.Image) -> tuple[Image.Image, tuple[str, ...]]:
    """Convertire una sorgente ICC in sRGB, conservando l'alfa non premoltiplicato.

    Per RGB privo di profilo si assume sRGB con avviso. Il grigio senza
    caratterizzazione e le modalità diverse da RGB/RGBA/L/LA sono rifiutati.
    Le trasparenze tRNS RGB e grigio diventano un canale alfa.
    Il profilo incorporato nei pixel restituiti descrive sempre l'uscita.
    """
    if image.mode not in {"RGB", "RGBA", "L", "LA"}:
        raise ColorError("Modalità colore non supportata")
    profile = image.info.get("icc_profile")
    if "icc_profile" in image.info and profile is None:
        raise ColorError("Profilo ICC corrotto o incompleto")
    if image.mode in {"RGBA", "LA"}:
        alpha = image.getchannel("A")
    elif "transparency" in image.info:
        alpha = image.convert("RGBA").getchannel("A")
    else:
        alpha = None
    pixels = image.convert("L" if image.mode in {"L", "LA"} else "RGB")
    output = _SRGB_PROFILE
    warnings = ()
    if profile is None:
        if pixels.mode != "RGB":
            raise ColorError("Grigio senza profilo ICC: caratterizzazione mancante")
        warnings = ("Profilo assente: assunto sRGB",)
        result = pixels
    else:
        try:
            source = ImageCms.ImageCmsProfile(BytesIO(profile))
            expected = "GRAY" if pixels.mode == "L" else "RGB"
            if source.profile.xcolor_space.strip() != expected:
                raise ColorError("Profilo ICC incompatibile con i canali")
            # Un risultato già marcato con questo profilo non va riconvertito.
            if profile == _SRGB_BYTES:
                result = pixels.copy()
            else:
                result = ImageCms.profileToProfile(
                    pixels, source, output, outputMode="RGB"
                )
        except ColorError:
            raise
        except (OSError, ValueError, TypeError, ImageCms.PyCMSError) as exc:
            raise ColorError(
                "Profilo ICC corrotto o conversione non disponibile"
            ) from exc
    if alpha is not None:
        result.putalpha(alpha)
    result.info.clear()
    result.info["icc_profile"] = _SRGB_BYTES
    return result, warnings


def provisional_gray_profile() -> bytes:
    """Profilo grigio provvisorio con curva tonale sRGB, non validato in stampa."""
    from struct import pack, pack_into, unpack_from

    data = bytearray(_SRGB_BYTES)
    data[16:20] = b"GRAY"
    description = "QuadrOne grigio provvisorio - curva sRGB".encode("utf-16-be")
    description_tag = (
        b"mluc"
        + bytes(4)
        + pack(">II", 1, 12)
        + b"itIT"
        + pack(">II", len(description), 28)
        + description
    )
    while len(data) % 4:
        data.append(0)
    description_offset = len(data)
    data.extend(description_tag)
    pack_into(">I", data, 0, len(data))
    curve_found = description_found = False
    for index in range(unpack_from(">I", data, 128)[0]):
        offset = 132 + index * 12
        if data[offset : offset + 4] == b"rTRC":
            data[offset : offset + 4] = b"kTRC"
            curve_found = True
        elif data[offset : offset + 4] == b"desc":
            pack_into(">II", data, offset + 4, description_offset, len(description_tag))
            description_found = True
    if not curve_found or not description_found:
        raise ColorError("Profilo sRGB privo dei tag richiesti")
    return bytes(data)


def to_gray(image: Image.Image, profile: bytes | None = None) -> Image.Image:
    """Convertire il composito sRGB opaco in grigio ICC a 8 bit.

    Il profilo di destinazione predefinito è provvisorio; il chiamante può
    fornire un profilo ICC grigio validato. Il risultato appartiene al chiamante.
    """
    if image.mode != "RGB" or "transparency" in image.info:
        raise ColorError("Composito RGB opaco richiesto")
    source = image.info.get("icc_profile")
    if source != _SRGB_BYTES:
        raise ColorError("Composito nello spazio di lavoro sRGB richiesto")
    if profile is None:
        profile = provisional_gray_profile()
    try:
        target = ImageCms.ImageCmsProfile(BytesIO(profile))
        if target.profile.xcolor_space.strip() != "GRAY":
            raise ColorError("Profilo ICC di destinazione non grigio")
        result = ImageCms.profileToProfile(image, _SRGB_PROFILE, target, outputMode="L")
    except ColorError:
        raise
    except (OSError, ValueError, TypeError, ImageCms.PyCMSError) as exc:
        raise ColorError(
            "Profilo ICC grigio corrotto o conversione non disponibile"
        ) from exc
    result.info.clear()
    result.info["icc_profile"] = profile
    return result
