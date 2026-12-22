from typing import Self

from custom_components.see_time_light_plug.lib.domain.plug_management.plugs.plug_state import PlugState
from custom_components.see_time_light_plug.lib.domain.shared.generic_builder import GenericBuilder


class PlugStateBuilder(GenericBuilder[PlugState]):
    """Builder for the PlugState model."""

    DEFAULT_VALUES = PlugState(
        device_id=0x5A242000,
        device_name="Prise connecté",
        hostname="STPlug",
        ip_address="192.168.1.70",
        mac_address="68:C6:3A:98:83:ED",
        is_on=False,
        power=0.0,
    )

    def build(self) -> PlugState:
        return PlugState(**self.props)

    def with_device_id(self, device_id: int) -> Self:
        """Set the device id of the plug."""
        return self._set_value("device_id", device_id)

    def with_device_name(self, device_name: str) -> Self:
        """Set the broadcast name of the plug."""
        return self._set_value("device_name", device_name)

    def with_hostname(self, hostname: str) -> Self:
        """Set the hostname of the plug."""
        return self._set_value("hostname", hostname)

    def with_ip_address(self, ip_address: str) -> Self:
        """Set the IP address of the plug."""
        return self._set_value("ip_address", ip_address)

    def with_mac_address(self, mac_address: str) -> Self:
        """Set the MAC address of the plug."""
        return self._set_value("mac_address", mac_address)

    def with_is_on(self, is_on: bool) -> Self:
        """Set whether the plug is switched on."""
        return self._set_value("is_on", is_on)

    def with_power(self, power: float) -> Self:
        """Set the power drawn by the plug, in watts."""
        return self._set_value("power", power)
