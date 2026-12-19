"""Crocini fisici su un foglio raster RGB o L a 300 PPI."""

from dataclasses import dataclass
from math import floor, isfinite
from typing import Literal

from PIL import Image

from quadrone.core.geometry import Geometry, mm_to_px


@dataclass(frozen=True)
class Segment:
    x0: float
    y0: float
    x1: float
    y1: float


def segments(geometry: Geometry, *, distance_mm: float = 10) -> tuple[Segment, ...]:
    """Otto segmenti in mm, con estremità piatte e coordinate assolute."""
    f, s = geometry.front, geometry.sheet
    if not isfinite(distance_mm) or distance_mm < 0:
        raise ValueError("Distanza finita non negativa richiesta")
    if not (s.x0 == s.y0 == 0 and 0 < f.x0 < f.x1 < s.x1 and 0 < f.y0 < f.y1 < s.y1):
        raise ValueError("Geometria del foglio non valida")
    if distance_mm >= min(f.x0, f.y0, s.x1 - f.x1, s.y1 - f.y1):
        raise ValueError("Distanza troppo grande per i segni")
    return tuple(
        [Segment(x, 0, x, f.y0 - distance_mm) for x in (f.x0, f.x1)]
        + [Segment(x, f.y1 + distance_mm, x, s.y1) for x in (f.x0, f.x1)]
        + [Segment(0, y, f.x0 - distance_mm, y) for y in (f.y0, f.y1)]
        + [Segment(f.x1 + distance_mm, y, s.x1, y) for y in (f.y0, f.y1)]
    )


def draw_marks(
    image: Image.Image,
    geometry: Geometry,
    *,
    mode: Literal["black", "white", "auto", "custom"] = "black",
    color: int | tuple[int, int, int] | None = None,
    distance_mm: float = 10,
    width_pt: float = 0.5,
    _origin_y: int = 0,
    _in_place: bool = False,
) -> Image.Image:
    """Disegna su copia; auto sceglie il maggior contrasto medio per segmento."""
    if (
        image.mode not in ("RGB", "L")
        or image.width != mm_to_px(geometry.sheet.width)
        or (not _in_place and image.height != mm_to_px(geometry.sheet.height))
    ):
        raise ValueError("Foglio RGB o L a 300 PPI richiesto")
    if mode not in ("black", "white", "auto", "custom"):
        raise ValueError("Modalità crocini sconosciuta")
    if not isfinite(width_pt) or width_pt <= 0:
        raise ValueError("Spessore positivo richiesto")
    if mode == "custom":
        values = (color,) if type(color) is int else color
        if (
            (image.mode == "L" and type(color) is not int)
            or not isinstance(values, tuple)
            or len(values) != (1 if image.mode == "L" else 3)
            or any(type(v) is not int or not 0 <= v <= 255 for v in values)
        ):
            raise ValueError("Tinta incompatibile con il foglio")
    elif color is not None:
        raise ValueError("Tinta ammessa solo in modalità custom")
    result = image if _in_place else image.copy()
    pixels = result.load()
    source = image.load()
    originals = {}
    factor = 300 / 25.4
    half = width_pt * 300 / 72 / 2
    for seg in segments(geometry, distance_mm=distance_mm):
        vertical = seg.x0 == seg.x1
        center = (seg.x0 if vertical else seg.y0) * factor
        start = mm_to_px(seg.y0 if vertical else seg.x0)
        end = mm_to_px(seg.y1 if vertical else seg.x1)
        cross_limit = image.width if vertical else mm_to_px(geometry.sheet.height)
        cross_start = max(0, floor(center - half))
        cross_end = min(cross_limit, floor(center + half) + 1)
        samples = []
        for along in range(start, end):
            for cross in range(cross_start, cross_end):
                coverage = max(
                    0.0, min(cross + 1, center + half) - max(cross, center - half)
                )
                if coverage:
                    x, y = (cross, along) if vertical else (along, cross)
                    if _origin_y <= y < _origin_y + image.height:
                        samples.append((x, y - _origin_y, coverage))
        if not samples:
            continue
        if mode == "auto":
            luminance = sum(
                (
                    p
                    if isinstance(p := originals.get((x, y), source[x, y]), int)
                    else 0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2]
                )
                * a
                for x, y, a in samples
            ) / sum(a for _, _, a in samples)
            ink = 0 if luminance >= 127.5 else 255
        else:
            ink = color if mode == "custom" else 255 if mode == "white" else 0
        for x, y, coverage in samples:
            old = originals.setdefault((x, y), source[x, y])
            target = ink if image.mode == "L" or isinstance(ink, tuple) else (ink,) * 3
            if image.mode == "L":
                pixels[x, y] = round(old * (1 - coverage) + target * coverage)
            else:
                pixels[x, y] = tuple(
                    round(a * (1 - coverage) + b * coverage)
                    for a, b in zip(old, target, strict=True)
                )
    return result
