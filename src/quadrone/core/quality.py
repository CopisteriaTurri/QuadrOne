"""Qualità della sorgente dalla scala fisica uniforme dopo EXIF."""

from dataclasses import dataclass

from quadrone.core import PrintOptions, Transform


@dataclass(frozen=True)
class Quality:
    effective_ppi: float
    enlargement: float


def quality(transform: Transform) -> Quality:
    """PPI e pixel di uscita per pixel sorgente, senza metadati DPI."""
    scale = transform.scale_mm_per_px
    return Quality(25.4 / scale, scale * (PrintOptions.ppi / 25.4))
