"""Estensione raster di un fronte già campionato, senza conversioni colore."""

from copy import deepcopy

from PIL import Image


def extend_edges(
    front: Image.Image,
    padding: tuple[int, int, int, int],
    *,
    tints: dict[str, int | tuple[int, int, int]] | None = None,
) -> Image.Image:
    """Estende sinistra, alto, destra, basso; tinte nei canali del fronte.

    Supporta L e RGB a 8 bit. Gli angoli appartengono ad alto/basso.
    Senza tinta ripete il pixel valido più vicino, anche agli angoli.
    Restituisce pixel indipendenti e una copia indipendente dei metadati.
    """
    if front.mode not in ("RGB", "L") or min(front.size) <= 0:
        raise ValueError("Fronte RGB o L non vuoto richiesto")
    if len(padding) != 4 or any(
        isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in padding
    ):
        raise ValueError("Quattro estensioni intere non negative richieste")
    colors = dict(tints or {})
    if colors.keys() - {"left", "top", "right", "bottom"}:
        raise ValueError("Lato sconosciuto")
    for color in colors.values():
        channels = (color,) if front.mode == "L" else color
        if not isinstance(channels, tuple) or len(channels) != len(front.getbands()):
            raise ValueError("Tinta incompatibile con i canali del fronte")
        if any(type(v) is not int or not 0 <= v <= 255 for v in channels):
            raise ValueError("Canali tinta interi fra 0 e 255 richiesti")
    left, top, right, bottom = padding
    w, h = front.size
    result = Image.new(front.mode, (left + w + right, top + h + bottom))
    result.info = deepcopy(front.info)
    result.paste(front, (left, top))
    for side, box, target in (
        ("left", (0, 0, 1, h), (0, top, left, top + h)),
        ("right", (w - 1, 0, w, h), (left + w, top, left + w + right, top + h)),
    ):
        if target[2] > target[0]:
            strip = front.crop(box).resize(
                (target[2] - target[0], h), Image.Resampling.NEAREST
            )
            result.paste(colors.get(side, strip), target)
    for side, row, target in (
        ("top", top, (0, 0, result.width, top)),
        ("bottom", top + h - 1, (0, top + h, result.width, result.height)),
    ):
        if target[3] > target[1]:
            strip = result.crop((0, row, result.width, row + 1)).resize(
                (result.width, target[3] - target[1]), Image.Resampling.NEAREST
            )
            result.paste(colors.get(side, strip), target)
    return result
