from dataclasses import FrozenInstanceError, replace

import pytest

from quadrone.core import (
    BorderMode,
    Canvas,
    MarkMode,
    MarksSettings,
    Preset,
    PrintOptions,
    Recipe,
    Sides,
    Source,
    Transform,
)


@pytest.mark.parametrize(
    "preset,expected",
    zip(Preset, [(300, 400), (400, 500), (400, 600), (500, 700), (700, 1000)]),
)
def test_presets(preset, expected):
    assert Canvas.from_preset(preset) == Canvas(*expected)
    assert Canvas.from_preset(preset, landscape=True) == Canvas(*expected[::-1])
    assert PrintOptions().ppi == 300


@pytest.mark.parametrize("value", [0, -1, float("nan"), float("inf")])
def test_invalid_dimensions(value):
    with pytest.raises(ValueError):
        Canvas(value, 600)
    with pytest.raises(ValueError):
        Canvas(400, value)
    with pytest.raises(ValueError):
        Transform(scale_mm_per_px=value)


def test_warning_and_revision():
    original = Recipe(Source("synthetic-grid", 1200, 1800), Canvas(400, 600))
    revised = replace(original, sides=Sides(thickness_mm=40))
    assert revised.sides.return_mm == -10
    assert revised.sides.warnings
    assert original.sides.return_mm == 10
    assert not original.sides.warnings
    with pytest.raises(FrozenInstanceError):
        original.canvas.width_mm = 500
    with pytest.raises((TypeError, FrozenInstanceError)):
        original.output.ppi = 72


@pytest.mark.parametrize("width", [0, -1, 1.5, True])
def test_source_dimensions(width):
    with pytest.raises(ValueError):
        Source("synthetic", width, 100)


@pytest.mark.parametrize(
    "changes",
    [
        {"color": [1, 2, 3]},
        {"overrides": [["left", BorderMode.MIRROR]]},
        {"overrides": (["left", BorderMode.MIRROR],)},
    ],
)
def test_border_settings_reject_mutable_containers(changes):
    from quadrone.core import BorderSettings

    with pytest.raises(ValueError):
        BorderSettings(**changes)


def test_marks_settings_defaults():
    settings = MarksSettings()
    assert settings.mode == MarkMode.AUTO
    assert settings.color == (0, 0, 0)
    assert settings.distance_mm == 10.0
    assert settings.width_pt == 0.5
    recipe = Recipe(Source("sintetico", 600, 800), Canvas(400, 600))
    assert recipe.marks == settings
    assert recipe.output.marks is True


@pytest.mark.parametrize(
    "changes",
    [
        {"mode": "auto"},
        {"color": [0, 0, 0]},
        {"color": (0, 0)},
        {"color": (0, 0, 256)},
        {"distance_mm": -1},
        {"distance_mm": float("nan")},
        {"width_pt": 0},
        {"width_pt": -0.5},
        {"width_pt": float("inf")},
    ],
)
def test_marks_settings_reject_invalid(changes):
    with pytest.raises(ValueError):
        MarksSettings(**changes)


def test_marks_settings_immutable():
    settings = MarksSettings()
    with pytest.raises(FrozenInstanceError):
        settings.distance_mm = 5.0


def test_output_marks_is_single_switch():
    from dataclasses import replace

    recipe = Recipe(Source("sintetico", 600, 800), Canvas(400, 600))
    off = replace(recipe, output=replace(recipe.output, marks=False))
    assert off.output.marks is False
    assert off.marks == recipe.marks
