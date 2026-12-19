"""Rendering di riferimento del foglio, indipendente dalla GUI."""

from collections.abc import Callable
from copy import deepcopy
from math import floor

from PIL import Image

from quadrone.core import Transform
from quadrone.core.geometry import Geometry, mm_to_px
from quadrone.imaging.composition import Border, compose_coordinates
from quadrone.imaging.marks import draw_marks
from quadrone.imaging.resample import _weights


class RenderCancelled(Exception):
    """Rendering annullato dal chiamante."""


def render(
    image: Image.Image,
    transform: Transform,
    geometry: Geometry,
    *,
    sides: dict[str, Border] | None = None,
    reserve_mm: float = 3,
    progress: Callable[[int, int], None] | None = None,
    cancelled: Callable[[], bool] | None = None,
    marks: bool = True,
    _rows: tuple[int, int] | None = None,
) -> Image.Image:
    """Restituisce un foglio RGB o L a 300 PPI; il chiamante possiede il risultato.

    Il callback riceve righe completate e totali. L'annullamento è verificato
    prima di ogni riga e prima dei crocini; le immagini temporanee sono chiuse.
    """
    if image.mode not in ("L", "RGB") or min(image.size) <= 0:
        raise ValueError("Sorgente RGB o L non vuota richiesta")
    sheet, graphic = geometry.sheet, geometry.graphic.raster()
    if sheet.x0 != 0 or sheet.y0 != 0:
        raise ValueError("Origine del foglio non valida")
    width, height = mm_to_px(sheet.width), mm_to_px(sheet.height)
    if width <= 0 or height <= 0:
        raise ValueError("Foglio vuoto")
    start, stop = _rows if _rows is not None else (0, height)
    if not 0 <= start < stop <= height:
        raise ValueError("Intervallo righe non valido")
    result = Image.new(image.mode, (width, stop - start), "white")
    result.info = deepcopy(image.info)
    try:
        src, dst = image.load(), result.load()
        scale = max(1.0, (25.4 / 300) / transform.scale_mm_per_px)
        channels = len(image.getbands())
        # A scala 1:1 i centri coincidono e Lanczos restituisce il pixel
        # originale. La sorgente copre anche tutti i bordi automatici.
        direct = (
            transform == Transform(25.4 / 300)
            and image.size == (width, height)
            and sides is None
        )
        left, right = max(0, graphic.x0), min(width, graphic.x1)
        for y in range(start, stop):
            if cancelled and cancelled():
                raise RenderCancelled()
            if direct:
                if graphic.y0 <= y < graphic.y1 and left < right:
                    if y == max(0, graphic.y0):
                        # Mantieni le verifiche di fronte e riserva.
                        compose_coordinates(
                            transform,
                            image.size,
                            geometry.front,
                            (left + 0.5) * 25.4 / 300,
                            (y + 0.5) * 25.4 / 300,
                            reserve_mm=reserve_mm,
                        )
                    with image.crop((left, y, right, y + 1)) as row:
                        result.paste(row, (left, y - start))
                if progress:
                    progress(y + 1, height)
                continue
            for x in range(width):
                xm, ym = (x + 0.5) * 25.4 / 300, (y + 0.5) * 25.4 / 300
                if not (graphic.x0 <= x < graphic.x1 and graphic.y0 <= y < graphic.y1):
                    continue
                coordinate = compose_coordinates(
                    transform,
                    image.size,
                    geometry.front,
                    xm,
                    ym,
                    sides=sides,
                    reserve_mm=reserve_mm,
                )
                if isinstance(coordinate, int) or len(coordinate) == 3:
                    if (image.mode == "L" and type(coordinate) is not int) or (
                        image.mode == "RGB" and not isinstance(coordinate, tuple)
                    ):
                        raise ValueError("Tinta incompatibile con la sorgente")
                    dst[x, y - start] = coordinate
                    continue
                sx, sy = coordinate
                values = [0.0] * channels
                for iy, wy in _weights(sy, scale, image.height):
                    for ix, wx in _weights(sx, scale, image.width):
                        pixel = src[ix, iy]
                        for c, value in enumerate((pixel,) if channels == 1 else pixel):
                            values[c] += value * wx * wy
                value = tuple(min(255, max(0, floor(v + 0.5))) for v in values)
                dst[x, y - start] = value[0] if channels == 1 else value
            if progress:
                progress(y + 1, height)
        if cancelled and cancelled():
            raise RenderCancelled()
        if marks:
            marked = draw_marks(result, geometry, _origin_y=start, _in_place=True)
            result = marked
        return result
    except BaseException:
        result.close()
        raise


def render_blocks(image, transform, geometry, *, block_rows=256, **kwargs):
    """Produce strisce globali; chiude ciascun blocco quando il consumer avanza."""
    if type(block_rows) is not int or block_rows <= 0:
        raise ValueError("Altezza blocco intera positiva richiesta")
    height = mm_to_px(geometry.sheet.height)
    for y in range(0, height, block_rows):
        block = render(
            image, transform, geometry, _rows=(y, min(height, y + block_rows)), **kwargs
        )
        try:
            yield block
        finally:
            block.close()
