"""Ricampionamento Lanczos di riferimento in coordinate globali."""

from math import ceil, floor, pi, sin

from PIL import Image

from quadrone.core import Transform
from quadrone.core.transform import to_source


def _weights(position: float, scale: float, size: int) -> list[tuple[int, float]]:
    center = position - 0.5
    radius = 3 * scale
    weights = []
    for i in range(floor(center - radius) + 1, ceil(center + radius)):
        x = (center - i) / scale
        weight = (
            1.0 if x == 0 else sin(pi * x) * sin(pi * x / 3) / (pi * pi * x * x / 3)
        )
        weights.append((min(size - 1, max(0, i)), weight))
    total = sum(weight for _, weight in weights)
    return [(i, weight / total) for i, weight in weights]


def resample(
    image: Image.Image,
    transform: Transform,
    region: tuple[int, int, int, int],
    *,
    ppi: float = 300,
) -> Image.Image:
    """Campiona una regione semiaperta globale; estende i bordi per clamp."""
    from math import isfinite

    if image.mode not in ("RGB", "L") or image.width == 0 or image.height == 0:
        raise ValueError("Sorgente RGB o L non vuota richiesta")
    if len(region) != 4 or any(type(v) is not int for v in region):
        raise ValueError("Regione intera richiesta")
    x0, y0, x1, y1 = region
    if x1 <= x0 or y1 <= y0 or not isfinite(ppi) or ppi <= 0:
        raise ValueError("Regione e risoluzione positive richieste")
    step = 25.4 / ppi
    scale = max(1.0, step / transform.scale_mm_per_px)
    output = Image.new(image.mode, (x1 - x0, y1 - y0))
    src = image.load()
    dst = output.load()
    channels = 3 if image.mode == "RGB" else 1
    for y in range(y0, y1):
        for x in range(x0, x1):
            sx, sy = to_source(transform, (x + 0.5) * step, (y + 0.5) * step)
            wx, wy = _weights(sx, scale, image.width), _weights(sy, scale, image.height)
            values = [0.0] * channels
            for iy, weight_y in wy:
                for ix, weight_x in wx:
                    pixel = src[ix, iy]
                    components = (pixel,) if channels == 1 else pixel
                    for c in range(channels):
                        values[c] += components[c] * weight_x * weight_y
            result = tuple(min(255, max(0, floor(v + 0.5))) for v in values)
            dst[x - x0, y - y0] = result[0] if channels == 1 else result
    output.info = image.info.copy()
    return output
