"""Fixtures of the end-to-end tests."""

from collections.abc import AsyncGenerator, Awaitable, Callable
from unittest.mock import MagicMock, patch

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant.common import MockConfigEntry

from custom_components.see_time_light_plug.const import CONF_PASSWORD, CONF_USER_ID, DOMAIN
from custom_components.see_time_light_plug.lib.domain.tests.frame_factory import (
    PLUG_DEVICE_ID,
    PLUG_IP,
    PLUG_MAC,
    build_frame,
)
from custom_components.see_time_light_plug.lib.infrastructure.dtos.see_time.plug_frame_payload import PlugFramePayload
from custom_components.see_time_light_plug.lib.infrastructure.providers.plug_state_listener_stub import (
    PlugStateListenerStub,
)

type PushFrame = Callable[..., Awaitable[None]]

# A sample (non-secret) user id used across the control tests.
PLUG_USER_ID = 0x1A2B3C4D

MODULE_PATH = "custom_components.see_time_light_plug.apps.home_assistant.home_assistant_module"


@pytest.fixture
def udp_client() -> PlugStateListenerStub:
    """Return the plug-state listener used by the integration."""
    client = PlugStateListenerStub()
    client.state = PlugFramePayload.to_plug_state(build_frame())
    return client


@pytest.fixture
async def config_entry(hass: HomeAssistant, udp_client: PlugStateListenerStub) -> AsyncGenerator[MockConfigEntry]:
    """Return an entry added to Home Assistant, not set up. The listener is replaced by the stub."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=PLUG_MAC,
        title="Prise connecté",
        data={"host": PLUG_IP, "port": 20003, "device_id": PLUG_DEVICE_ID},
    )
    entry.add_to_hass(hass)
    with (
        patch(f"{MODULE_PATH}.PlugStateListenerUdp", return_value=udp_client),
        patch("custom_components.see_time_light_plug.config_flow.PlugStateListenerUdp", return_value=udp_client),
    ):
        yield entry
        udp_client.close()
        await hass.async_block_till_done()


@pytest.fixture
def control_client() -> MagicMock:
    """Return a stub of the plug controller, so the tests never open a socket to a plug."""
    return MagicMock()


@pytest.fixture
async def config_entry_with_control(
    hass: HomeAssistant, udp_client: PlugStateListenerStub, control_client: MagicMock
) -> AsyncGenerator[MockConfigEntry]:
    """Return an entry that carries control credentials, with both adapters replaced by stubs."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=PLUG_MAC,
        title="Prise connecté",
        data={
            "host": PLUG_IP,
            "port": 20003,
            "device_id": PLUG_DEVICE_ID,
            CONF_PASSWORD: "test-password",
            CONF_USER_ID: PLUG_USER_ID,
        },
    )
    entry.add_to_hass(hass)
    with (
        patch(f"{MODULE_PATH}.PlugStateListenerUdp", return_value=udp_client),
        patch(f"{MODULE_PATH}.PlugControllerTcp", return_value=control_client),
        patch("custom_components.see_time_light_plug.config_flow.PlugStateListenerUdp", return_value=udp_client),
    ):
        yield entry
        udp_client.close()
        await hass.async_block_till_done()


@pytest.fixture
def push_frame(hass: HomeAssistant, udp_client: PlugStateListenerStub) -> PushFrame:
    """Return a function that simulates a frame of the plug, received in another thread."""

    async def _push(*, is_on: bool, power_mw: int = 0) -> None:
        state = PlugFramePayload.to_plug_state(build_frame(is_on=is_on, power_mw=power_mw))
        await hass.async_add_executor_job(udp_client.push, state)
        await hass.async_block_till_done()

    return _push
