"""Rettangoli fisici e raster semiaperti con origine comune sul foglio."""

from dataclasses import dataclass
from math import floor, isfinite

from quadrone.core import Canvas, Sides


@dataclass(frozen=True)
class Rect:
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def width(self) -> float:
        return self.x1 - self.x0

    @property
    def height(self) -> float:
        return self.y1 - self.y0

    def raster(self) -> "Rect":
        """Arrotonda gli estremi assoluti, mai le larghezze separatamente."""
        return Rect(*(mm_to_px(v) for v in (self.x0, self.y0, self.x1, self.y1)))


def mm_to_px(mm: float) -> int:
    if not isfinite(mm):
        raise ValueError("Coordinata finita richiesta")
    return floor(mm * 300 / 25.4 + 0.5)


@dataclass(frozen=True)
class Geometry:
    sheet: Rect
    front: Rect
    sides: Rect
    graphic: Rect
    safety: Rect | None
    warnings: tuple[str, ...]


def geometry(
    canvas: Canvas, sides: Sides = Sides(), *, margin_mm: float = 10
) -> Geometry:
    """Calcola in mm; una guida di sicurezza impossibile viene omessa."""
    if not isfinite(margin_mm) or margin_mm < 0:
        raise ValueError("Margine finito non negativo richiesto")
    b, t = sides.bleed_mm, sides.thickness_mm
    origin = b + margin_mm
    w, h = canvas.width_mm, canvas.height_mm
    front = Rect(origin, origin, origin + w, origin + h)
    safety = (
        Rect(origin + 10, origin + 10, origin + w - 10, origin + h - 10)
        if min(w, h) > 20
        else None
    )
    warnings = sides.warnings
    if safety is None:
        warnings += ("Guida di sicurezza incompatibile con il fronte",)
    return Geometry(
        Rect(0, 0, w + 2 * origin, h + 2 * origin),
        front,
        Rect(origin - t, origin - t, front.x1 + t, front.y1 + t),
        Rect(margin_mm, margin_mm, front.x1 + b, front.y1 + b),
        safety,
        warnings,
    )
