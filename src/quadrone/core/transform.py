"""Coordinate continue pixel sorgente ↔ mm foglio e ritaglio Riempi."""

from math import cos, isfinite, radians, sin

from quadrone.core import Source, Transform
from quadrone.core.geometry import Rect


def _rotation(angle: float) -> tuple[float, float]:
    return cos(radians(angle % 360)), sin(radians(angle % 360))


def to_sheet(transform: Transform, x: float, y: float) -> tuple[float, float]:
    """Mappa coordinate continue; i centri dei pixel sono a n + 0,5."""
    c, s = _rotation(transform.rotation_deg)
    scale = transform.scale_mm_per_px
    return (
        transform.x_mm + scale * (c * x - s * y),
        transform.y_mm + scale * (s * x + c * y),
    )


def to_source(transform: Transform, x: float, y: float) -> tuple[float, float]:
    """Inversa della trasformazione uniforme, senza arrotondamenti raster."""
    c, s = _rotation(transform.rotation_deg)
    dx, dy = x - transform.x_mm, y - transform.y_mm
    return (
        (c * dx + s * dy) / transform.scale_mm_per_px,
        (-s * dx + c * dy) / transform.scale_mm_per_px,
    )


def fill(
    source: Source,
    front: Rect,
    *,
    rotation_deg: float = 0,
    reserve_mm: float = 3,
    zoom: float = 1,
    offset_x_mm: float = 0,
    offset_y_mm: float = 0,
) -> Transform:
    """Riempi il fronte esteso, limitando lo spostamento alla copertura.

    Zoom relativo alla scala minima ruotata (almeno 1). Gli offset richiesti
    sono in assi foglio rispetto alla posizione centrata; vengono limitati
    negli assi della sorgente per conservare tutti e quattro i vertici.
    """
    values = (
        front.x0,
        front.y0,
        front.x1,
        front.y1,
        rotation_deg,
        reserve_mm,
        zoom,
        offset_x_mm,
        offset_y_mm,
    )
    if not all(isfinite(v) for v in values):
        raise ValueError("Parametri finiti richiesti")
    if front.width <= 0 or front.height <= 0 or reserve_mm < 0 or zoom < 1:
        raise ValueError("Fronte positivo, riserva non negativa e zoom >= 1 richiesti")
    c, s = _rotation(rotation_deg)
    w, h = front.width + 2 * reserve_mm, front.height + 2 * reserve_mm
    half_x, half_y = (abs(c) * w + abs(s) * h) / 2, (abs(s) * w + abs(c) * h) / 2
    scale = max(2 * half_x / source.width_px, 2 * half_y / source.height_px) * zoom
    limit_x = max(0, scale * source.width_px / 2 - half_x)
    limit_y = max(0, scale * source.height_px / 2 - half_y)
    dx = min(limit_x, max(-limit_x, c * offset_x_mm + s * offset_y_mm))
    dy = min(limit_y, max(-limit_y, -s * offset_x_mm + c * offset_y_mm))
    cx = (front.x0 + front.x1) / 2 + c * dx - s * dy
    cy = (front.y0 + front.y1) / 2 + s * dx + c * dy
    return Transform(
        scale,
        cx - scale * (c * source.width_px - s * source.height_px) / 2,
        cy - scale * (s * source.width_px + c * source.height_px) / 2,
        rotation_deg,
    )
