"""Composizione puntuale dei bordi, indipendente dal filtro finale."""

from dataclasses import dataclass
from fractions import Fraction
from math import isfinite, nextafter
from typing import Literal

from quadrone.core import Transform
from quadrone.core.geometry import Rect
from quadrone.core.transform import _rotation
from quadrone.imaging.borders import border_coordinates, original_coordinates

Mode = Literal["auto", "mirror", "extend", "solid"]
Color = int | tuple[int, int, int]


@dataclass(frozen=True)
class Border:
    mode: Mode = "auto"
    color: Color | None = None

    def __post_init__(self):
        if self.mode not in ("auto", "mirror", "extend", "solid"):
            raise ValueError("Modalità bordo sconosciuta")
        if self.mode == "solid":
            values = (self.color,) if type(self.color) is int else self.color
            if not isinstance(values, tuple) or len(values) != (
                1 if type(self.color) is int else 3
            ):
                raise ValueError("Tinta L o RGB richiesta")
            if any(type(v) is not int or not 0 <= v <= 255 for v in values):
                raise ValueError("Canali tinta interi fra 0 e 255 richiesti")
        elif self.color is not None:
            raise ValueError("Tinta ammessa solo nella modalità tint")


def _extended_coordinates(
    transform: Transform, size: tuple[int, int], front: Rect, x: float, y: float
) -> tuple[float, float] | None:
    """Calcola senza cancellazione e mantiene semiaperto il dominio sorgente."""
    angle = transform.rotation_deg % 360
    cardinal = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}
    c, s = cardinal[angle] if angle in cardinal else _rotation(angle)
    f = Fraction
    dx, dy = f(x) - f(transform.x_mm), f(y) - f(transform.y_mm)
    scale = f(transform.scale_mm_per_px)
    sx = (f(c) * dx + f(s) * dy) / scale
    sy = (-f(s) * dx + f(c) * dy) / scale
    # Al bordo escluso vale il limite dal lato interno del fronte.
    ix = (f(front.x0) + f(front.x1)) / 2 - f(x)
    iy = (f(front.y0) + f(front.y1)) / 2 - f(y)
    dsx = f(c) * ix + f(s) * iy
    dsy = -f(s) * ix + f(c) * iy
    if not (0 <= sx <= size[0] and 0 <= sy <= size[1]):
        return None
    if (sx == size[0] and dsx >= 0) or (sy == size[1] and dsy >= 0):
        return None
    return (
        min(float(sx), nextafter(float(size[0]), 0)),
        min(float(sy), nextafter(float(size[1]), 0)),
    )


def compose_coordinates(
    transform: Transform,
    size: tuple[int, int],
    front: Rect,
    x_mm: float,
    y_mm: float,
    *,
    sides: dict[str, Border] | None = None,
    reserve_mm: float = 3,
) -> tuple[float, float] | Color:
    """Restituisce coordinate sorgente oppure tinta; alto/basso possiedono gli angoli.

    La sorgente deve coprire il fronte esteso della riserva. Il filtro e la
    validazione dei canali della tinta rispetto all'immagine sono del chiamante.
    """
    if not all(
        isfinite(v)
        for v in (front.x0, front.y0, front.x1, front.y1, x_mm, y_mm, reserve_mm)
    ):
        raise ValueError("Coordinate finite richieste")
    if front.width <= 0 or front.height <= 0 or reserve_mm < 0:
        raise ValueError("Fronte positivo e riserva non negativa richiesti")
    settings = sides or {}
    if settings.keys() - {"left", "right", "top", "bottom"} or any(
        not isinstance(v, Border) for v in settings.values()
    ):
        raise ValueError("Impostazioni dei lati non valide")
    original = original_coordinates(transform, size, x_mm, y_mm)
    side = (
        "top"
        if y_mm < front.y0
        else "bottom"
        if y_mm >= front.y1
        else "left"
        if x_mm < front.x0
        else "right"
        if x_mm >= front.x1
        else None
    )
    if side is None:
        if original is None:
            raise ValueError("La sorgente non copre il fronte")
        return original
    border = settings.get(side, Border())
    if border.mode == "solid":
        assert border.color is not None
        return border.color
    if border.mode == "auto" and original is not None:
        return original
    if border.mode == "extend":
        x = min(max(x_mm, front.x0), nextafter(front.x1, front.x0))
        y = min(max(y_mm, front.y0), nextafter(front.y1, front.y0))
        result = _extended_coordinates(transform, size, front, x, y)
    else:
        x, y = border_coordinates(transform, front, x_mm, y_mm, reserve_mm=reserve_mm)
        result = (x, y) if 0 <= x < size[0] and 0 <= y < size[1] else None
    if result is None:
        raise ValueError("La sorgente non copre il supporto richiesto")
    return result
