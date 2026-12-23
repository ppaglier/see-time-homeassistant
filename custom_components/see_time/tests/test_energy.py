"""End-to-end tests of the energy sensors and of the power of the plug itself."""

from collections.abc import Generator
from datetime import timedelta
from unittest.mock import MagicMock, patch

import pytest
from homeassistant.const import ATTR_UNIT_OF_MEASUREMENT, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import (
    MockConfigEntry,
    async_fire_time_changed,
    mock_restore_cache_with_extra_data,
)

from custom_components.see_time.const import CONF_DEVICE_POWER_OFF, CONF_DEVICE_POWER_ON, DOMAIN, FRAME_TIMEOUT
from custom_components.see_time.lib.domain.tests.frame_factory import PLUG_MAC
from custom_components.see_time.tests.conftest import PushFrame

pytestmark = pytest.mark.e2e

CLOCK = "custom_components.see_time.apps.home_assistant.entities.base_entities.see_time_energy_entity.time"


@pytest.fixture
def clock() -> Generator[MagicMock]:
    """Replace the clock of the energy sensors. Set `clock.monotonic.return_value`, in seconds."""
    with patch(CLOCK) as mock:
        mock.monotonic.return_value = 0
        yield mock


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def _sensor(hass: HomeAssistant, key: str) -> State:
    entity_id = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"{PLUG_MAC}_{key}")
    assert entity_id is not None
    state = hass.states.get(entity_id)
    assert state is not None
    return state


async def test_device_power(hass: HomeAssistant, config_entry: MockConfigEntry, push_frame: PushFrame) -> None:
    """Test that the plug itself draws 0.5 W when off and 0.9 W when on."""

    await _setup(hass, config_entry)
    assert _sensor(hass, "device_power").state == STATE_UNAVAILABLE

    await push_frame(is_on=False)
    assert float(_sensor(hass, "device_power").state) == 0.5
    await push_frame(is_on=True)
    assert float(_sensor(hass, "device_power").state) == 0.9
    assert _sensor(hass, "device_power").attributes[ATTR_UNIT_OF_MEASUREMENT] == "W"


async def test_energy_adds_up(
    hass: HomeAssistant, config_entry: MockConfigEntry, push_frame: PushFrame, clock: MagicMock
) -> None:
    """Test both energies, in their own unit, over one hour on and one hour off."""

    await _setup(hass, config_entry)
    await push_frame(is_on=True, power_mw=2_000_000)
    clock.monotonic.return_value = 3600
    await push_frame(is_on=False)
    assert float(_sensor(hass, "energy").state) == 2
    assert float(_sensor(hass, "device_consumption").state) == 0.9

    clock.monotonic.return_value = 7200
    await push_frame(is_on=False)
    assert float(_sensor(hass, "energy").state) == 2
    assert float(_sensor(hass, "device_consumption").state) == 1.4

    assert _sensor(hass, "energy").attributes[ATTR_UNIT_OF_MEASUREMENT] == "kWh"
    assert _sensor(hass, "device_consumption").attributes[ATTR_UNIT_OF_MEASUREMENT] == "Wh"


async def test_changing_the_device_power_keeps_the_total(
    hass: HomeAssistant, config_entry: MockConfigEntry, push_frame: PushFrame, clock: MagicMock
) -> None:
    """Test that new values apply at once, and only to the energy used from then on."""

    await _setup(hass, config_entry)
    await push_frame(is_on=True)
    clock.monotonic.return_value = 3600
    await push_frame(is_on=True)
    assert float(_sensor(hass, "device_consumption").state) == 0.9

    hass.config_entries.async_update_entry(
        config_entry, options={CONF_DEVICE_POWER_OFF: 0.2, CONF_DEVICE_POWER_ON: 2.0}
    )
    await hass.async_block_till_done()
    await push_frame(is_on=True)
    assert float(_sensor(hass, "device_power").state) == 2.0
    clock.monotonic.return_value = 7200
    await push_frame(is_on=False)
    assert float(_sensor(hass, "device_power").state) == 0.2
    assert float(_sensor(hass, "device_consumption").state) == 2.9


async def test_silence_is_not_counted(
    hass: HomeAssistant, config_entry: MockConfigEntry, push_frame: PushFrame, clock: MagicMock
) -> None:
    """Test that nothing is counted while the plug is unplugged, and that the total is kept."""

    await _setup(hass, config_entry)
    await push_frame(is_on=True, power_mw=1_000_000)
    clock.monotonic.return_value = 3600
    await push_frame(is_on=True, power_mw=1_000_000)

    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=FRAME_TIMEOUT + 1))
    await hass.async_block_till_done()
    assert _sensor(hass, "energy").state == STATE_UNAVAILABLE

    clock.monotonic.return_value = 36000
    await push_frame(is_on=True, power_mw=1_000_000)
    assert float(_sensor(hass, "energy").state) == 1


async def test_energy_is_restored(
    hass: HomeAssistant, config_entry: MockConfigEntry, push_frame: PushFrame, clock: MagicMock
) -> None:
    """Test that the totals survive a restart."""

    registry = er.async_get(hass)
    stored = []
    for key, value, unit in (("energy", 12.5, "kWh"), ("device_consumption", 42.0, "Wh")):
        entity_id = registry.async_get_or_create(
            "sensor", DOMAIN, f"{PLUG_MAC}_{key}", config_entry=config_entry
        ).entity_id
        stored.append((State(entity_id, str(value)), {"native_value": value, "native_unit_of_measurement": unit}))
    mock_restore_cache_with_extra_data(hass, stored)

    await _setup(hass, config_entry)
    await push_frame(is_on=True, power_mw=1_000_000)
    clock.monotonic.return_value = 3600
    await push_frame(is_on=True, power_mw=1_000_000)
    assert float(_sensor(hass, "energy").state) == 13.5
    assert float(_sensor(hass, "device_consumption").state) == 42.9
