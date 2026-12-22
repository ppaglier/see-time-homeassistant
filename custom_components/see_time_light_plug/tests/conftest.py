"""Fixtures of the end-to-end tests."""

from collections.abc import AsyncGenerator, Awaitable, Callable
from unittest.mock import MagicMock, patch

import pytest
from homeassistant.core import HomeAssistant
from pytest_homeassistant.common import MockConfigEntry

from custom_components.see_time_light_plug.const import CONF_PASSWORD, CONF_USER_ID, DOMAIN
from custom_components.see_time_light_plug.lib.domain.models import SmartPlugFrame
from custom_components.see_time_light_plug.lib.domain.tests.frame_factory import (
    PLUG_DEVICE_ID,
    PLUG_IP,
    PLUG_MAC,
    build_frame,
)
from custom_components.see_time_light_plug.tests.udp_client_stub import UdpClientStub

type PushFrame = Callable[..., Awaitable[None]]

# A sample (non-secret) user id used across the control tests.
PLUG_USER_ID = 0x1A2B3C4D


@pytest.fixture
def udp_client() -> UdpClientStub:
    """Return the client used by the integration."""
    client = UdpClientStub()
    client.frame = SmartPlugFrame.from_raw_data(build_frame())
    return client


@pytest.fixture
async def config_entry(hass: HomeAssistant, udp_client: UdpClientStub) -> AsyncGenerator[MockConfigEntry]:
    """Return an entry added to Home Assistant, not set up. The UDP client is replaced by the stub."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=PLUG_MAC,
        title="Prise connecté",
        data={"host": PLUG_IP, "port": 20003, "device_id": PLUG_DEVICE_ID},
    )
    entry.add_to_hass(hass)
    with (
        patch(
            "custom_components.see_time_light_plug.apps.home_assistant.see_time_light_plug_module.UdpClient",
            return_value=udp_client,
        ),
        patch("custom_components.see_time_light_plug.config_flow.UdpClient", return_value=udp_client),
    ):
        yield entry
        udp_client.close()
        await hass.async_block_till_done()


@pytest.fixture
def control_client() -> MagicMock:
    """Return a stub of the TCP control client, so the tests never open a socket to a plug."""
    return MagicMock()


@pytest.fixture
async def config_entry_with_control(
    hass: HomeAssistant, udp_client: UdpClientStub, control_client: MagicMock
) -> AsyncGenerator[MockConfigEntry]:
    """Return an entry that carries control credentials, with both clients replaced by stubs."""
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
    module_path = "custom_components.see_time_light_plug.apps.home_assistant.see_time_light_plug_module"
    with (
        patch(f"{module_path}.UdpClient", return_value=udp_client),
        patch(f"{module_path}.TcpControlClient", return_value=control_client),
        patch("custom_components.see_time_light_plug.config_flow.UdpClient", return_value=udp_client),
    ):
        yield entry
        udp_client.close()
        await hass.async_block_till_done()


@pytest.fixture
def push_frame(hass: HomeAssistant, udp_client: UdpClientStub) -> PushFrame:
    """Return a function that simulates a frame of the plug, received in another thread."""

    async def _push(*, is_on: bool, power_mw: int = 0) -> None:
        frame = SmartPlugFrame.from_raw_data(build_frame(is_on=is_on, power_mw=power_mw))
        await hass.async_add_executor_job(udp_client.push, frame)
        await hass.async_block_till_done()

    return _push
