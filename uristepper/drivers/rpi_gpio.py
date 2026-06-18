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
