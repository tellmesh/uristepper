# UriPack: uristepper

Self-contained Markpact — definitions, full source, run config. Unpack & run: `urisys markpact run uristepper/uristepper.markpact.md --as service` (writes `.markpact/`).

```yaml markpact:pack
apiVersion: urisys.io/v1
kind: UriPack
metadata:
  id: uristepper-pack
  version: 1.0.0
  language: python
description: Stepper motor URI pack (mock + rpi-gpio-step-dir drivers).
schemes:
- stepper
capabilities:
- id: stepper.status
  uri: stepper://{device}/axis/{axis}/query/status
  kind: query
  operation: stepper.status
  handler: python://uristepper.handlers:status
  side_effects: false
  approval: not_required
- id: stepper.enable
  uri: stepper://{device}/axis/{axis}/command/enable
  kind: command
  operation: stepper.enable
  handler: python://uristepper.handlers:enable
  side_effects: true
  approval: required
- id: stepper.disable
  uri: stepper://{device}/axis/{axis}/command/disable
  kind: command
  operation: stepper.disable
  handler: python://uristepper.handlers:disable
  side_effects: true
  approval: required
- id: stepper.stop
  uri: stepper://{device}/axis/{axis}/command/stop
  kind: command
  operation: stepper.stop
  handler: python://uristepper.handlers:stop
  side_effects: true
  approval: required
- id: stepper.home
  uri: stepper://{device}/axis/{axis}/command/home
  kind: command
  operation: stepper.home
  handler: python://uristepper.handlers:home
  side_effects: true
  approval: required
- id: stepper.move_relative
  uri: stepper://{device}/axis/{axis}/command/move-relative
  kind: command
  operation: stepper.move_relative
  handler: python://uristepper.handlers:move_relative
  side_effects: true
  approval: required
- id: stepper.move_absolute
  uri: stepper://{device}/axis/{axis}/command/move-absolute
  kind: command
  operation: stepper.move_absolute
  handler: python://uristepper.handlers:move_absolute
  side_effects: true
  approval: required
policy:
  default: deny_mutations_without_approval
runtime:
  default_environment: mock
  supports:
  - mock
  - local
  - docker
```

```yaml markpact:run
modes:
- pack
- service
- flow
- interface
- adapter
default: service
scheme: stepper
service:
  port: 8790
  wire: POST /uri/call
flow:
  ids: []
adapter:
  wire: POST /uri/call
  events: GET /events
```

```python markpact:module path=uristepper/__init__.py
from __future__ import annotations

from .routes import manifest_path, register

__version__ = "0.1.0"
__all__ = ["register", "manifest_path", "__version__"]
```

```python markpact:module path=uristepper/drivers/__init__.py
from __future__ import annotations

import os

from .mock import MockDriver
from .rpi_gpio import RpiGpioDriver


def make_driver(driver_name: str, state_path: str = ""):
    if driver_name == "mock":
        return MockDriver(state_path or os.environ.get("URISYS_STATE_PATH", ""))
    if driver_name == "rpi-gpio-step-dir":
        return RpiGpioDriver()
    raise RuntimeError(f"unknown stepper driver: {driver_name}")
```

```python markpact:module path=uristepper/drivers/mock.py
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
```

```python markpact:module path=uristepper/drivers/rpi_gpio.py
from __future__ import annotations


class RpiGpioDriver:
    """GPIO STEP/DIR sketch — requires Raspberry Pi OS and gpiozero/lgpio."""

    def _require_gpio(self) -> None:
        raise RuntimeError(
            "rpi-gpio-step-dir is not available in this environment; "
            "install gpiozero/lgpio on Raspberry Pi and run natively"
        )

    def status(self, device: str, axis: str, cfg: dict) -> dict:
        self._require_gpio()

    def enable(self, device: str, axis: str, cfg: dict) -> dict:
        self._require_gpio()

    def disable(self, device: str, axis: str, cfg: dict) -> dict:
        self._require_gpio()

    def stop(self, device: str, axis: str, cfg: dict) -> dict:
        self._require_gpio()

    def move_relative(
        self,
        device: str,
        axis: str,
        cfg: dict,
        steps: int,
        direction: str,
        speed_sps: float,
    ) -> dict:
        self._require_gpio()

    def move_absolute(
        self,
        device: str,
        axis: str,
        cfg: dict,
        position: int,
        speed_sps: float,
    ) -> dict:
        self._require_gpio()

    def home(self, device: str, axis: str, cfg: dict, direction: str, speed_sps: float) -> dict:
        self._require_gpio()
```

```python markpact:module path=uristepper/handlers.py
from __future__ import annotations

from functools import lru_cache

from .drivers import make_driver


def _device_profile(context: dict) -> dict:
    return context.get("device_profile") or context.get("config", {}).get("device_profile") or {}


def _device_axis(context: dict) -> tuple[str, str, dict, dict]:
    params = context.get("params", {})
    device = params.get("device")
    axis = params.get("axis")
    profile = _device_profile(context)
    axes = profile.get("axes", {})
    cfg = axes.get(axis, {})
    safety = profile.get("safety", {}).get(axis, {})
    if not cfg:
        raise RuntimeError(f"Axis not configured: {axis}")
    return device, axis, cfg, safety


@lru_cache(maxsize=16)
def _driver(driver_name: str, state_path: str = ""):
    # state_path is part of the cache key so tests and multi-instance runtimes do not share mock state accidentally.
    return make_driver(driver_name)


def _enforce_safety(payload: dict, safety: dict) -> None:
    if "steps" in payload and int(payload["steps"]) > int(safety.get("max_single_move_steps", 1000000)):
        raise RuntimeError("steps exceeds safety.max_single_move_steps")
    if "speed_sps" in payload and float(payload["speed_sps"]) > float(safety.get("max_speed_sps", 1000000)):
        raise RuntimeError("speed_sps exceeds safety.max_speed_sps")
    if "position" in payload:
        min_pos = safety.get("min_position_steps")
        max_pos = safety.get("max_position_steps")
        pos = int(payload["position"])
        if min_pos is not None and pos < int(min_pos):
            raise RuntimeError("position below safety.min_position_steps")
        if max_pos is not None and pos > int(max_pos):
            raise RuntimeError("position above safety.max_position_steps")


def _dry_or_driver(context: dict, cfg: dict):
    if context.get("dry_run"):
        return None
    return _driver(cfg.get("driver", "mock"), __import__("os").environ.get("URISYS_STATE_PATH", ""))


def status(payload: dict, context: dict) -> dict:
    device, axis, cfg, safety = _device_axis(context)
    drv = _dry_or_driver(context, cfg)
    if drv is None:
        return {"dry_run": True, "device": device, "axis": axis, "driver": cfg.get("driver", "mock"), "safety": safety}
    return drv.status(device, axis, cfg) | {"safety": safety}


def enable(payload: dict, context: dict) -> dict:
    device, axis, cfg, safety = _device_axis(context)
    drv = _dry_or_driver(context, cfg)
    if drv is None:
        return {"dry_run": True, "device": device, "axis": axis, "enabled": True}
    return drv.enable(device, axis, cfg)


def disable(payload: dict, context: dict) -> dict:
    device, axis, cfg, safety = _device_axis(context)
    drv = _dry_or_driver(context, cfg)
    if drv is None:
        return {"dry_run": True, "device": device, "axis": axis, "enabled": False}
    return drv.disable(device, axis, cfg)


def stop(payload: dict, context: dict) -> dict:
    device, axis, cfg, safety = _device_axis(context)
    drv = _dry_or_driver(context, cfg)
    if drv is None:
        return {"dry_run": True, "device": device, "axis": axis, "stopped": True}
    return drv.stop(device, axis, cfg)


def move_relative(payload: dict, context: dict) -> dict:
    device, axis, cfg, safety = _device_axis(context)
    _enforce_safety(payload, safety)
    steps = int(payload["steps"])
    direction = payload.get("direction", "cw")
    speed_sps = float(payload.get("speed_sps", safety.get("default_speed_sps", 200)))
    if direction not in ("cw", "ccw"):
        raise RuntimeError("direction must be cw or ccw")
    drv = _dry_or_driver(context, cfg)
    if drv is None:
        return {"dry_run": True, "device": device, "axis": axis, "steps": steps, "direction": direction, "speed_sps": speed_sps}
    return drv.move_relative(device, axis, cfg, steps, direction, speed_sps)


def move_absolute(payload: dict, context: dict) -> dict:
    device, axis, cfg, safety = _device_axis(context)
    _enforce_safety(payload, safety)
    position = int(payload["position"])
    speed_sps = float(payload.get("speed_sps", safety.get("default_speed_sps", 200)))
    drv = _dry_or_driver(context, cfg)
    if drv is None:
        return {"dry_run": True, "device": device, "axis": axis, "position": position, "speed_sps": speed_sps}
    return drv.move_absolute(device, axis, cfg, position, speed_sps)


def home(payload: dict, context: dict) -> dict:
    device, axis, cfg, safety = _device_axis(context)
    direction = payload.get("direction", safety.get("home_direction", "ccw"))
    speed_sps = float(payload.get("speed_sps", safety.get("home_speed_sps", 100)))
    drv = _dry_or_driver(context, cfg)
    if drv is None:
        return {"dry_run": True, "device": device, "axis": axis, "homed": True, "direction": direction, "speed_sps": speed_sps}
    return drv.home(device, axis, cfg, direction, speed_sps)
```

```python markpact:module path=uristepper/routes.py
from __future__ import annotations

from importlib.resources import files

from uri_control.edge.manifest import register_manifest_file


def manifest_path():
    return files(__package__).joinpath("manifest.yaml")


def register(runtime):
    register_manifest_file(runtime, manifest_path())
```

```markdown markpact:docs
# uristepper

`stepper://` URI capability pack — manifest-first, compatible with `urisysedge.Runtime`.

## Layout

~~~text
uristepper/
  manifest.yaml      # routes + handler refs
  routes.py          # register(runtime)
  handlers.py        # axis commands + safety
  drivers/           # mock (default), rpi-gpio-step-dir (sketch)
  markpacts/         # contract + implementation markpacts
~~~

HTTP edge runtime lives in sibling repo [`uristepperedge`](../uristepperedge/).  
Docker demo: [`uristepper-docker`](../uristepper-docker/).

Licensed under Apache-2.0.
```

