SECONDS_PER_HOUR = 3600


class EnergyMeter:
    """Turns successive power readings into energy, with a left Riemann sum.

    Each reading is held until the next one. Times are in seconds, from any clock that never goes backwards.
    """

    def __init__(self) -> None:
        self.energy_wh = 0.0
        self._last_reading: tuple[float, float] | None = None

    def add_reading(self, power: float, at: float) -> None:
        """Count the energy used since the previous reading, then hold this power (in watts)."""

        if self._last_reading is not None:
            last_power, last_at = self._last_reading
            self.energy_wh += last_power * (at - last_at) / SECONDS_PER_HOUR
        self._last_reading = (power, at)

    def pause(self) -> None:
        """Stop counting until the next reading: the time in between is not counted."""

        self._last_reading = None
