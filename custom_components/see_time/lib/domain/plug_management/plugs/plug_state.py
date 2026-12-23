from custom_components.see_time.lib.domain.shared.custom_model import CustomModel

# What the plug itself draws, in watts. The plug does not report it: these are fixed values.
DEVICE_POWER_OFF = 0.5
DEVICE_POWER_ON = 0.9


class PlugState(CustomModel):
    """The state a plug broadcasts on the network."""

    device_id: int
    device_name: str
    hostname: str
    ip_address: str
    mac_address: str
    is_on: bool
    power: float

    @property
    def device_power(self) -> float:
        """The power drawn by the plug itself, in watts. It is not part of `power`."""
        return DEVICE_POWER_ON if self.is_on else DEVICE_POWER_OFF
