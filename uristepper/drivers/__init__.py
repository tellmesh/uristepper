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
