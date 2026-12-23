from custom_components.see_time.lib.domain.shared.custom_model import CustomModel


class PlugState(CustomModel):
    """The state a plug broadcasts on the network."""

    device_id: int
    device_name: str
    hostname: str
    ip_address: str
    mac_address: str
    is_on: bool
    power: float

    def get_device_power(self, *, when_off: float, when_on: float) -> float:
        """Return the power drawn by the plug itself, in watts. The plug does not report it: it is not in `power`."""
        return when_on if self.is_on else when_off
