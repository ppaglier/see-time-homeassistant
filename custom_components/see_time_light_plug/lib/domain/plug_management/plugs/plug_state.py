from custom_components.see_time_light_plug.lib.domain.shared.custom_model import CustomModel


class PlugState(CustomModel):
    """The state a plug broadcasts on the network."""

    device_id: int
    device_name: str
    hostname: str
    ip_address: str
    mac_address: str
    is_on: bool
    power: float
