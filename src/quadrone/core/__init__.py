"""Dati immutabili del lavoro, indipendenti dalla GUI e dai decoder."""

from dataclasses import dataclass, field
from enum import StrEnum
from math import isfinite
from typing import ClassVar


def _positive(**values: float) -> None:
    for name, value in values.items():
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{name}: richiesto un valore finito positivo")


class Preset(StrEnum):
    CM_30_40 = "30x40"
    CM_40_50 = "40x50"
    CM_40_60 = "40x60"
    CM_50_70 = "50x70"
    CM_70_100 = "70x100"


@dataclass(frozen=True)
class Source:
    """Identificativo asset e dimensioni pixel dopo normalizzazione EXIF."""

    asset_id: str
    width_px: int
    height_px: int

    def __post_init__(self) -> None:
        if not self.asset_id.strip():
            raise ValueError("Identificativo sorgente vuoto")
        for value in (self.width_px, self.height_px):
            if type(value) is not int or value <= 0:
                raise ValueError("Dimensioni pixel intere positive richieste")


@dataclass(frozen=True)
class Transform:
    """Origine della foto in mm sul foglio; scala mm/pixel, rotazione oraria."""

    scale_mm_per_px: float = 1.0
    x_mm: float = 0.0
    y_mm: float = 0.0
    rotation_deg: float = 0.0

    def __post_init__(self) -> None:
        _positive(scale=self.scale_mm_per_px)
        if not all(isfinite(v) for v in (self.x_mm, self.y_mm, self.rotation_deg)):
            raise ValueError("Trasformazione non finita")


@dataclass(frozen=True)
class Canvas:
    width_mm: float
    height_mm: float

    def __post_init__(self) -> None:
        _positive(width=self.width_mm, height=self.height_mm)

    @classmethod
    def from_preset(cls, preset: Preset, *, landscape: bool = False) -> "Canvas":
        width, height = (int(v) * 10 for v in Preset(preset).value.split("x"))
        return cls(height, width) if landscape else cls(width, height)


class BorderMode(StrEnum):
    AUTO = "auto"
    MIRROR = "mirror"
    EXTEND = "extend"
    SOLID = "solid"


class MarkMode(StrEnum):
    AUTO = "auto"
    BLACK = "black"
    WHITE = "white"
    CUSTOM = "custom"


@dataclass(frozen=True)
class Sides:
    thickness_mm: float = 20.0
    bleed_mm: float = 30.0
    top: BorderMode = BorderMode.AUTO
    right: BorderMode = BorderMode.AUTO
    bottom: BorderMode = BorderMode.AUTO
    left: BorderMode = BorderMode.AUTO

    def __post_init__(self) -> None:
        for value in (self.thickness_mm, self.bleed_mm):
            if not isfinite(value) or value < 0:
                raise ValueError("Misure dei lati finite non negative richieste")
        for mode in (self.top, self.right, self.bottom, self.left):
            if not isinstance(mode, BorderMode):
                raise ValueError("Modalità bordo non valida")

    @property
    def return_mm(self) -> float:
        return self.bleed_mm - self.thickness_mm

    @property
    def warnings(self) -> tuple[str, ...]:
        if self.return_mm < 0:
            return ("Abbondanza inferiore allo spessore: risvolto insufficiente",)
        return ()


class ColorMode(StrEnum):
    RGB = "RGB"
    GRAY = "GRAY"


@dataclass(frozen=True)
class PrintOptions:
    ppi: ClassVar[int] = 300
    color: ColorMode = ColorMode.RGB
    marks: bool = True

    def __post_init__(self) -> None:
        if not isinstance(self.color, ColorMode) or type(self.marks) is not bool:
            raise ValueError("Opzioni di stampa non valide")


@dataclass(frozen=True)
class BorderSettings:
    """Modalità globale e override espliciti; offset in mm di originale conservato."""

    mode: BorderMode = BorderMode.AUTO
    color: tuple[int, int, int] = (255, 255, 255)
    reserve_mm: float = 3.0
    overrides: tuple[tuple[str, BorderMode], ...] = ()

    def __post_init__(self):
        if not isinstance(self.mode, BorderMode):
            raise ValueError("Modalità globale non valida")
        if not isfinite(self.reserve_mm) or not 0 <= self.reserve_mm <= 30:
            raise ValueError("Offset compreso fra 0 e 30 mm richiesto")
        if (
            not isinstance(self.color, tuple)
            or len(self.color) != 3
            or any(type(v) is not int or not 0 <= v <= 255 for v in self.color)
        ):
            raise ValueError("Tinta RGB richiesta")
        if not isinstance(self.overrides, tuple) or not all(
            isinstance(item, tuple) and len(item) == 2 for item in self.overrides
        ):
            raise ValueError("Override dei lati non valido")
        names = [name for name, mode in self.overrides]
        if len(set(names)) != len(names) or any(
            name not in ("top", "right", "bottom", "left")
            or not isinstance(mode, BorderMode)
            for name, mode in self.overrides
        ):
            raise ValueError("Override dei lati non valido")

    def effective(self, side: str) -> BorderMode:
        return dict(self.overrides).get(side, self.mode)


@dataclass(frozen=True)
class MarksSettings:
    """Crocini: modo colore, tinta, distanza e spessore in pt.

    L'attivazione è `PrintOptions.marks`, unica fonte per on/off.
    """

    mode: MarkMode = MarkMode.AUTO
    color: tuple[int, int, int] = (0, 0, 0)
    distance_mm: float = 10.0
    width_pt: float = 0.5

    def __post_init__(self):
        if not isinstance(self.mode, MarkMode):
            raise ValueError("Modo crocini non valido")
        if (
            not isinstance(self.color, tuple)
            or len(self.color) != 3
            or any(type(v) is not int or not 0 <= v <= 255 for v in self.color)
        ):
            raise ValueError("Tinta RGB richiesta")
        if not isfinite(self.distance_mm) or self.distance_mm < 0:
            raise ValueError("Distanza finita non negativa richiesta")
        if not isfinite(self.width_pt) or self.width_pt <= 0:
            raise ValueError("Spessore positivo richiesto")


@dataclass(frozen=True)
class Recipe:
    source: Source
    canvas: Canvas
    transform: Transform = field(default_factory=Transform)
    sides: Sides = field(default_factory=Sides)
    output: PrintOptions = field(default_factory=PrintOptions)
    borders: BorderSettings = field(default_factory=BorderSettings)
    marks: MarksSettings = field(default_factory=MarksSettings)
