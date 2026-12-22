"""Tests of the PlugState builder."""

import pytest

from custom_components.see_time_light_plug.lib.domain.plug_management.plugs.plug_state_builder import PlugStateBuilder


@pytest.mark.unit
def test_builder_defaults() -> None:
    """Test that the builder returns the default plug state."""
    state = PlugStateBuilder().build()
    assert state.is_on is False
    assert state.power == 0.0


@pytest.mark.unit
def test_builder_is_immutable() -> None:
    """Test that a with_* method returns a new builder and leaves the original untouched."""
    base = PlugStateBuilder()
    changed = base.with_is_on(True).with_power(12.5).with_device_id(0x1234)

    assert base.build().is_on is False
    assert changed.build().is_on is True
    assert changed.build().power == 12.5
    assert changed.build().device_id == 0x1234


@pytest.mark.unit
def test_builder_sets_every_field() -> None:
    """Test that each field can be set through its with_* method."""
    state = (
        PlugStateBuilder()
        .with_device_name("Lamp")
        .with_hostname("host")
        .with_ip_address("10.0.0.5")
        .with_mac_address("AA:BB:CC:DD:EE:FF")
        .build()
    )
    assert state.device_name == "Lamp"
    assert state.hostname == "host"
    assert state.ip_address == "10.0.0.5"
    assert state.mac_address == "AA:BB:CC:DD:EE:FF"
