from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from uri_control.edge.runtime import Runtime

import uristepper


def _runtime(profile: dict, tmp: Path) -> Runtime:
    os.environ["URISYS_STATE_PATH"] = str(tmp / "state.json")
    rt = Runtime(events_path=tmp / "events.jsonl", config={"device_profile": profile})
    uristepper.register(rt)
    return rt


def _profile() -> dict:
    root = Path(__file__).resolve().parents[1]
    docker_profile = root.parent / "uristepper-docker" / "config" / "device-profile.json"
    if docker_profile.exists():
        return json.loads(docker_profile.read_text(encoding="utf-8"))
    return {
        "axes": {"x": {"driver": "mock"}},
        "safety": {"x": {"max_single_move_steps": 10000, "max_speed_sps": 1200}},
    }


def test_status_and_move():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        rt = _runtime(_profile(), tmp)
        status = rt.call("stepper://machine-01/axis/x/query/status")
        assert status["ok"]
        assert status["result"]["axis"] == "x"

        denied = rt.call("stepper://machine-01/axis/x/command/enable")
        assert not denied["ok"]
        assert denied["type"] == "policy_denied"

        moved = rt.call(
            "stepper://machine-01/axis/x/command/move-relative",
            {"steps": 100, "direction": "cw", "speed_sps": 250},
            {"approved": True},
        )
        assert moved["ok"]
        after = rt.call("stepper://machine-01/axis/x/query/status")
        assert after["result"]["position_steps"] == 100


def test_safety_limit():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        rt = _runtime(_profile(), tmp)
        blocked = rt.call(
            "stepper://machine-01/axis/x/command/move-relative",
            {"steps": 1_000_000, "direction": "cw", "speed_sps": 250},
            {"approved": True},
        )
        assert not blocked["ok"]
        assert "safety" in blocked["error"]
