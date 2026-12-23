"""End-to-end tests of the switch: it appears only with credentials, and drives the control client."""

from unittest.mock import MagicMock

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from custom_components.see_time.const import CONF_PASSWORD, CONF_USER_ID, DOMAIN
from custom_components.see_time.lib.domain.shared.exceptions import SeeTimeControlException
from custom_components.see_time.lib.domain.tests.frame_factory import PLUG_MAC
from custom_components.see_time.tests.conftest import PushFrame

pytestmark = pytest.mark.e2e

# The device id carried by the captured frames (big-endian), used by every control command.
PLUG_DEVICE_ID = 0x5A242000


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> str:
    """Set up the entry and return the entity ID of the switch."""
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    entity_id = er.async_get(hass).async_get_entity_id("switch", DOMAIN, f"{PLUG_MAC}_plug")
    assert entity_id is not None
    return entity_id


def _state(hass: HomeAssistant, entity_id: str) -> str:
    state = hass.states.get(entity_id)
    assert state is not None
    return state.state


async def _call(hass: HomeAssistant, service: str, entity_id: str) -> None:
    await hass.services.async_call("switch", service, {"entity_id": entity_id}, blocking=True)


async def test_no_switch_without_credentials(hass: HomeAssistant, config_entry: MockConfigEntry) -> None:
    """Test that an entry without credentials stays read-only: no switch entity is created."""

    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert er.async_get(hass).async_get_entity_id("switch", DOMAIN, f"{PLUG_MAC}_plug") is None


async def test_only_one_entity_shows_the_state(
    hass: HomeAssistant, config_entry_with_control: MockConfigEntry, push_frame: PushFrame
) -> None:
    """Test that the switch and the binary sensor replace each other when the credentials change."""

    def _main_entities() -> list[tuple[str, str]]:
        entities = er.async_entries_for_config_entry(er.async_get(hass), config_entry_with_control.entry_id)
        return [(entity.domain, entity.unique_id) for entity in entities if entity.domain != "sensor"]

    switch, binary_sensor = ("switch", f"{PLUG_MAC}_plug"), ("binary_sensor", f"{PLUG_MAC}_is_on")
    with_credentials = dict(config_entry_with_control.data)
    without_credentials = {k: v for k, v in with_credentials.items() if k not in (CONF_PASSWORD, CONF_USER_ID)}

    await _setup(hass, config_entry_with_control)
    assert _main_entities() == [switch]

    hass.config_entries.async_update_entry(config_entry_with_control, data=without_credentials)
    await hass.async_block_till_done()
    assert _main_entities() == [binary_sensor]
    await push_frame(is_on=True)
    entity_id = er.async_get(hass).async_get_entity_id(binary_sensor[0], DOMAIN, binary_sensor[1])
    assert entity_id is not None
    state = hass.states.get(entity_id)
    assert state is not None
    assert (state.state, state.name) == (STATE_ON, config_entry_with_control.title)

    hass.config_entries.async_update_entry(config_entry_with_control, data=with_credentials)
    await hass.async_block_till_done()
    assert _main_entities() == [switch]


async def test_switch_is_the_main_entity(hass: HomeAssistant, config_entry_with_control: MockConfigEntry) -> None:
    """Test that the switch takes the name of the plug, with nothing added."""

    entity_id = await _setup(hass, config_entry_with_control)
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.name == config_entry_with_control.title


async def test_switch_follows_the_frames(
    hass: HomeAssistant, config_entry_with_control: MockConfigEntry, push_frame: PushFrame
) -> None:
    """Test that the switch is unavailable until the first frame, then mirrors the plug."""

    entity_id = await _setup(hass, config_entry_with_control)
    assert _state(hass, entity_id) == STATE_UNAVAILABLE

    await push_frame(is_on=True)
    assert _state(hass, entity_id) == STATE_ON

    await push_frame(is_on=False)
    assert _state(hass, entity_id) == STATE_OFF


async def test_turn_on_and_off_drive_the_client(
    hass: HomeAssistant,
    config_entry_with_control: MockConfigEntry,
    control_client: MagicMock,
    push_frame: PushFrame,
) -> None:
    """Test that the service calls the control client and shows the new state before the next frame."""

    entity_id = await _setup(hass, config_entry_with_control)
    await push_frame(is_on=False)

    await _call(hass, "turn_on", entity_id)
    control_client.set_state.assert_called_once_with(device_id=PLUG_DEVICE_ID, on=True)
    assert _state(hass, entity_id) == STATE_ON  # optimistic, before the plug confirms

    # The confirming broadcast keeps it on and clears the optimistic value.
    await push_frame(is_on=True)
    assert _state(hass, entity_id) == STATE_ON

    control_client.reset_mock()
    await _call(hass, "turn_off", entity_id)
    control_client.set_state.assert_called_once_with(device_id=PLUG_DEVICE_ID, on=False)
    assert _state(hass, entity_id) == STATE_OFF


async def test_turn_on_failure_is_reported(
    hass: HomeAssistant,
    config_entry_with_control: MockConfigEntry,
    control_client: MagicMock,
    push_frame: PushFrame,
) -> None:
    """Test that a command the plug refuses raises, and the state does not pretend it worked."""

    entity_id = await _setup(hass, config_entry_with_control)
    await push_frame(is_on=False)

    control_client.set_state.side_effect = SeeTimeControlException("boom")
    with pytest.raises(HomeAssistantError):
        await _call(hass, "turn_on", entity_id)
    assert _state(hass, entity_id) == STATE_OFF


async def test_no_command_before_the_first_frame(
    hass: HomeAssistant, config_entry_with_control: MockConfigEntry, control_client: MagicMock
) -> None:
    """Test that the switch is unavailable before the first frame, so Home Assistant sends no command."""

    entity_id = await _setup(hass, config_entry_with_control)
    assert _state(hass, entity_id) == STATE_UNAVAILABLE

    await _call(hass, "turn_on", entity_id)
    control_client.set_state.assert_not_called()
