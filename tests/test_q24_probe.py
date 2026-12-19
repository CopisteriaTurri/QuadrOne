"""Regressioni dei limiti e delle misure del benchmark sintetico."""

import importlib.util
from pathlib import Path

import pytest

pytest.importorskip("resource")

spec = importlib.util.spec_from_file_location(
    "q24_probe", Path(__file__).parents[1] / "scripts" / "q24_probe.py"
)
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


def test_geometry_uses_absolute_rounding():
    layout, size = probe.probe_geometry((101.64233333333333, 100))
    assert size[0] == 1201
    assert size[0] == probe.mm_to_px(layout.sheet.width)


def test_oversize_rejected_before_render():
    with pytest.raises(ValueError, match="massimo Q24"):
        probe.probe_geometry((1580, 1580))


def test_unavailable_cgroup_preserves_measurements(monkeypatch):
    def unavailable(self):
        raise OSError("cgroup assente")

    monkeypatch.setattr(Path, "read_text", unavailable)
    assert probe.memory_limit() == "indisponibile"
