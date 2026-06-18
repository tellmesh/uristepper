from __future__ import annotations

import json
from pathlib import Path


class MockDriver:
    def __init__(self, state_path: str = ""):
        self.state_path = Path(state_path) if state_path else None
        self._state: dict[str, dict] = self._load()

    def _load(self) -> dict[str, dict]:
        if self.state_path and self.state_path.exists():
            return json.loads(self.state_path.read_text(encoding="utf-8"))
        return {}

    def _save(self) -> None:
        if self.state_path is None:
            return
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(json.dumps(self._state, ensure_ascii=False), encoding="utf-8")

    def _axis(self, device: str, axis: str) -> dict:
        key = f"{device}:{axis}"
        if key not in self._state:
            self._state[key] = {"enabled": False, "position_steps": 0, "moving": False}
        return self._state[key]

    def status(self, device: str, axis: str, cfg: dict) -> dict:
        st = self._axis(device, axis)
        return {
            "device": device,
            "axis": axis,
            "enabled": st["enabled"],
            "position_steps": st["position_steps"],
            "moving": st.get("moving", False),
            "driver": cfg.get("driver", "mock"),
        }

    def enable(self, device: str, axis: str, cfg: dict) -> dict:
        st = self._axis(device, axis)
        st["enabled"] = True
        self._save()
        return {"device": device, "axis": axis, "enabled": True}

    def disable(self, device: str, axis: str, cfg: dict) -> dict:
        st = self._axis(device, axis)
        st["enabled"] = False
        st["moving"] = False
        self._save()
        return {"device": device, "axis": axis, "enabled": False}

    def stop(self, device: str, axis: str, cfg: dict) -> dict:
        st = self._axis(device, axis)
        st["moving"] = False
        self._save()
        return {"device": device, "axis": axis, "stopped": True}

    def move_relative(
        self,
        device: str,
        axis: str,
        cfg: dict,
        steps: int,
        direction: str,
        speed_sps: float,
    ) -> dict:
        st = self._axis(device, axis)
        delta = steps if direction == "cw" else -steps
        st["position_steps"] += delta
        st["moving"] = False
        self._save()
        return {
            "device": device,
            "axis": axis,
            "steps": steps,
            "direction": direction,
            "speed_sps": speed_sps,
            "position_steps": st["position_steps"],
        }

    def move_absolute(
        self,
        device: str,
        axis: str,
        cfg: dict,
        position: int,
        speed_sps: float,
    ) -> dict:
        st = self._axis(device, axis)
        st["position_steps"] = position
        st["moving"] = False
        self._save()
        return {
            "device": device,
            "axis": axis,
            "position": position,
            "speed_sps": speed_sps,
            "position_steps": st["position_steps"],
        }

    def home(self, device: str, axis: str, cfg: dict, direction: str, speed_sps: float) -> dict:
        st = self._axis(device, axis)
        st["position_steps"] = 0
        st["moving"] = False
        self._save()
        return {
            "device": device,
            "axis": axis,
            "homed": True,
            "direction": direction,
            "speed_sps": speed_sps,
            "position_steps": 0,
        }
