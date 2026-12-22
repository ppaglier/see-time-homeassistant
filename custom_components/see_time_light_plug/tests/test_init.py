"""End-to-end tests of the setup, the entity and the unload."""

from datetime import timedelta

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import (
    ATTR_UNIT_OF_MEASUREMENT,
    EVENT_HOMEASSISTANT_STOP,
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.see_time_light_plug.const import DOMAIN, FRAME_TIMEOUT
from custom_components.see_time_light_plug.lib.domain.tests.frame_factory import PLUG_MAC
from custom_components.see_time_light_plug.lib.infrastructure.providers.plug_state_listener_stub import (
    PlugStateListenerStub,
)
from custom_components.see_time_light_plug.tests.conftest import PushFrame

pytestmark = pytest.mark.e2e


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> str:
    """Set up the entry and return the entity ID of the plug state."""
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    entity_id = er.async_get(hass).async_get_entity_id("binary_sensor", DOMAIN, f"{PLUG_MAC}_is_on")
    assert entity_id is not None
    return entity_id


def _state(hass: HomeAssistant, entity_id: str) -> str:
    state = hass.states.get(entity_id)
    assert state is not None
    return state.state


async def test_state_follows_the_frames(
    hass: HomeAssistant, config_entry: MockConfigEntry, push_frame: PushFrame
) -> None:
    """Test that the entity is unavailable until the first frame, then follows the plug."""

    entity_id = await _setup(hass, config_entry)
    assert _state(hass, entity_id) == STATE_UNAVAILABLE

    await push_frame(is_on=True)
    assert _state(hass, entity_id) == STATE_ON

    await push_frame(is_on=False)
    assert _state(hass, entity_id) == STATE_OFF


async def test_power_sensor(hass: HomeAssistant, config_entry: MockConfigEntry, push_frame: PushFrame) -> None:
    """Test that the power is shown in watts."""

    await _setup(hass, config_entry)
    entity_id = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"{PLUG_MAC}_power")
    assert entity_id is not None
    assert _state(hass, entity_id) == STATE_UNAVAILABLE

    await push_frame(is_on=True, power_mw=908814)
    state = hass.states.get(entity_id)
    assert state is not None
    assert float(state.state) == 908.814
    assert state.attributes[ATTR_UNIT_OF_MEASUREMENT] == "W"


async def test_unavailable_when_the_plug_stops_sending(
    hass: HomeAssistant, config_entry: MockConfigEntry, push_frame: PushFrame
) -> None:
    """Test that an unplugged device becomes unavailable, stays so on a manual refresh, and recovers."""

    entity_id = await _setup(hass, config_entry)
    await push_frame(is_on=True)

    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=FRAME_TIMEOUT + 1))
    await hass.async_block_till_done()
    assert _state(hass, entity_id) == STATE_UNAVAILABLE

    await async_setup_component(hass, "homeassistant", {})
    await hass.services.async_call("homeassistant", "update_entity", {"entity_id": entity_id}, blocking=True)
    assert _state(hass, entity_id) == STATE_UNAVAILABLE

    await push_frame(is_on=True)
    assert _state(hass, entity_id) == STATE_ON


async def test_unload_and_reload(
    hass: HomeAssistant, config_entry: MockConfigEntry, udp_client: PlugStateListenerStub, push_frame: PushFrame
) -> None:
    """Test that unloading ends the listening thread, and that the entry can be set up again."""

    await _setup(hass, config_entry)
    await push_frame(is_on=True)
    assert udp_client.is_listening

    assert await hass.config_entries.async_unload(config_entry.entry_id)
    assert not udp_client.is_listening

    entity_id = await _setup(hass, config_entry)
    await push_frame(is_on=True)
    assert _state(hass, entity_id) == STATE_ON


async def test_late_frame_is_ignored_after_unload(
    hass: HomeAssistant, config_entry: MockConfigEntry, push_frame: PushFrame
) -> None:
    """Test that a frame already on its way when the entry is unloaded has no effect."""

    entity_id = await _setup(hass, config_entry)
    await hass.config_entries.async_unload(config_entry.entry_id)
    await push_frame(is_on=True)
    assert _state(hass, entity_id) == STATE_UNAVAILABLE


async def test_home_assistant_stop_ends_the_thread(
    hass: HomeAssistant, config_entry: MockConfigEntry, udp_client: PlugStateListenerStub, push_frame: PushFrame
) -> None:
    """Test that the listening thread ends when Home Assistant stops."""

    await _setup(hass, config_entry)
    await push_frame(is_on=True)

    hass.bus.async_fire(EVENT_HOMEASSISTANT_STOP)
    await hass.async_block_till_done()
    assert not udp_client.is_listening


async def test_setup_retries_when_the_port_is_unavailable(
    hass: HomeAssistant, config_entry: MockConfigEntry, udp_client: PlugStateListenerStub
) -> None:
    """Test that a port already used is retried later."""

    udp_client.open_error = OSError("Address already in use")
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.state is ConfigEntryState.SETUP_RETRY
