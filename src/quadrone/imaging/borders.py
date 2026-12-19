"""Mappatura continua dei bordi, indipendente dal filtro di ricampionamento."""

from math import isfinite

from quadrone.core import Transform
from quadrone.core.geometry import Rect
from quadrone.core.transform import to_source


def reflect(value: float, lower: float, upper: float) -> float:
    """Ripiega periodicamente su un intervallo, senza duplicare distanze."""
    if not all(isfinite(v) for v in (value, lower, upper)) or upper <= lower:
        raise ValueError("Intervallo finito con estensione positiva richiesto")
    width = upper - lower
    phase = (value - lower) % (2 * width)
    return lower + min(phase, 2 * width - phase)


def border_coordinates(
    transform: Transform,
    front: Rect,
    x_mm: float,
    y_mm: float,
    *,
    reserve_mm: float = 3,
) -> tuple[float, float]:
    """Specchio negli assi foglio oltre fronte + riserva, anche agli angoli.

    La trasformazione deve coprire il rettangolo esteso (come prodotto da
    fill). Restituisce coordinate continue sorgente, prima del filtro.
    """
    if not isfinite(reserve_mm) or reserve_mm < 0:
        raise ValueError("Riserva finita non negativa richiesta")
    return to_source(
        transform,
        reflect(x_mm, front.x0 - reserve_mm, front.x1 + reserve_mm),
        reflect(y_mm, front.y0 - reserve_mm, front.y1 + reserve_mm),
    )


def original_coordinates(
    transform: Transform, size: tuple[int, int], x_mm: float, y_mm: float
) -> tuple[float, float] | None:
    """Recupera originale oltre il fronte solo dove la sorgente esiste."""
    if any(isinstance(v, bool) or not isinstance(v, int) or v <= 0 for v in size):
        raise ValueError("Dimensioni sorgente intere positive richieste")
    if not all(isfinite(v) for v in (x_mm, y_mm)):
        raise ValueError("Coordinate finite richieste")
    x, y = to_source(transform, x_mm, y_mm)
    return (x, y) if 0 <= x < size[0] and 0 <= y < size[1] else None
