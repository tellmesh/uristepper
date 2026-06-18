from __future__ import annotations

from importlib.resources import files

import yaml


def test_manifest_loads():
    raw = files("uristepper").joinpath("manifest.yaml").read_text(encoding="utf-8")
    data = yaml.safe_load(raw)
    assert data["scheme"] == "stepper"
    assert len(data["uri_patterns"]) == 7
    handlers = data["handlers"]["python"]
    assert handlers["stepper.move_relative"] == "python://uristepper.handlers:move_relative"
