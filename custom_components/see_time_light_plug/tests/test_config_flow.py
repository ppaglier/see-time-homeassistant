"""End-to-end tests of the config, reconfigure and options flows."""

from collections.abc import Generator
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant.common import MockConfigEntry

from custom_components.see_time_light_plug.const import CONF_PASSWORD, CONF_USER_ID, DOMAIN
from custom_components.see_time_light_plug.lib.domain.models import SmartPlugFrame
from custom_components.see_time_light_plug.lib.domain.tests.frame_factory import PLUG_IP, PLUG_MAC, build_frame
from custom_components.see_time_light_plug.lib.infrastructure.providers.tcp_control_client import (
    PlugAuthenticationError,
    PlugConnectionError,
)
from custom_components.see_time_light_plug.tests.udp_client_stub import UdpClientStub

pytestmark = pytest.mark.e2e

USER_INPUT = {"host": PLUG_IP, "port": 20003}
# The device id carried by the frames the stub returns.
PLUG_DEVICE_ID = 0x5A242000


@pytest.fixture(autouse=True)
def patch_client(udp_client: UdpClientStub) -> Generator[None]:
    """Replace the UDP client, and skip the setup of the created entries."""
    with (
        patch("custom_components.see_time_light_plug.config_flow.UdpClient", return_value=udp_client),
        patch("custom_components.see_time_light_plug.async_setup_entry", return_value=True),
    ):
        yield


async def _submit_user_step(hass: HomeAssistant, user_input: dict[str, Any]) -> dict[str, Any]:
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    return dict(await hass.config_entries.flow.async_configure(result["flow_id"], user_input))


async def test_user_step_creates_an_entry(hass: HomeAssistant) -> None:
    """Test that the entry is named after the plug and identified by its MAC address."""

    result = await _submit_user_step(hass, {"host": f" {PLUG_IP} ", "port": 20003})

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Prise connecté"
    assert result["data"] == USER_INPUT
    assert result["result"].unique_id == PLUG_MAC


@pytest.mark.parametrize(
    ("receive_error", "host", "expected_error"),
    [
        (TimeoutError(), PLUG_IP, "cannot_connect"),
        (OSError("in use"), PLUG_IP, "port_unavailable"),
        (RuntimeError("boom"), PLUG_IP, "unknown"),
        (None, "plug.local", "invalid_host"),
    ],
)
async def test_user_step_errors(
    hass: HomeAssistant,
    udp_client: UdpClientStub,
    receive_error: Exception | None,
    host: str,
    expected_error: str,
) -> None:
    """Test that each failure shows its error, and that the user can try again."""

    udp_client.receive_error = receive_error
    result = await _submit_user_step(hass, {"host": host, "port": 20003})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": expected_error}

    udp_client.receive_error = None
    result = dict(await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT))
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_user_step_with_credentials_creates_a_controllable_plug(hass: HomeAssistant) -> None:
    """Test that valid credentials are verified against the plug and stored with the user id as a number."""

    control_client = MagicMock()
    with patch(
        "custom_components.see_time_light_plug.config_flow.TcpControlClient", return_value=control_client
    ) as client_class:
        result = await _submit_user_step(
            hass, {**USER_INPUT, CONF_PASSWORD: "test-password", CONF_USER_ID: "0x1a2b3c4d"}
        )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {**USER_INPUT, CONF_PASSWORD: "test-password", CONF_USER_ID: 0x1A2B3C4D}
    assert client_class.call_args.kwargs["user_id"] == 0x1A2B3C4D
    control_client.verify_credentials.assert_called_once_with(device_id=PLUG_DEVICE_ID)


@pytest.mark.parametrize(
    ("extra_input", "verify_error", "expected_error"),
    [
        ({CONF_PASSWORD: "test-password"}, None, "incomplete_credentials"),
        ({CONF_USER_ID: "1a2b3c4d"}, None, "incomplete_credentials"),
        ({CONF_PASSWORD: "test-password", CONF_USER_ID: "nothex"}, None, "invalid_user_id"),
        ({CONF_PASSWORD: "test-password", CONF_USER_ID: "1a2b3c4d"}, PlugAuthenticationError(), "invalid_auth"),
        ({CONF_PASSWORD: "test-password", CONF_USER_ID: "1a2b3c4d"}, PlugConnectionError(), "control_unreachable"),
    ],
)
async def test_user_step_credential_errors(
    hass: HomeAssistant,
    extra_input: dict[str, Any],
    verify_error: Exception | None,
    expected_error: str,
) -> None:
    """Test that each credential problem shows its own error and keeps the form open."""

    control_client = MagicMock()
    control_client.verify_credentials.side_effect = verify_error
    with patch("custom_components.see_time_light_plug.config_flow.TcpControlClient", return_value=control_client):
        result = await _submit_user_step(hass, {**USER_INPUT, **extra_input})

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": expected_error}


async def test_reconfigure_prefills_and_updates_credentials(hass: HomeAssistant) -> None:
    """Test that the reconfigure step offers the stored user id and can update the credentials."""

    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=PLUG_MAC, data={**USER_INPUT, CONF_PASSWORD: "old", CONF_USER_ID: 0x1A2B3C4D}
    )
    entry.add_to_hass(hass)
    result = await entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "reconfigure"

    control_client = MagicMock()
    with patch("custom_components.see_time_light_plug.config_flow.TcpControlClient", return_value=control_client):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {**USER_INPUT, CONF_PASSWORD: "test-password", CONF_USER_ID: "1a2b3c4d"}
        )

    assert result["reason"] == "reconfigure_successful"
    assert entry.data == {**USER_INPUT, CONF_PASSWORD: "test-password", CONF_USER_ID: 0x1A2B3C4D}


async def test_user_step_updates_the_address_of_a_known_plug(hass: HomeAssistant, udp_client: UdpClientStub) -> None:
    """Test that a plug whose IP address changed is not added twice."""

    entry = MockConfigEntry(domain=DOMAIN, unique_id=PLUG_MAC, data=USER_INPUT)
    entry.add_to_hass(hass)
    udp_client.frame = SmartPlugFrame.from_raw_data(build_frame(ip_address="192.168.1.80"))

    result = await _submit_user_step(hass, {"host": "192.168.1.80", "port": 20003})

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert entry.data["host"] == "192.168.1.80"


async def test_reconfigure(hass: HomeAssistant, udp_client: UdpClientStub) -> None:
    """Test the reconfigure step: an error, then a new IP address."""

    entry = MockConfigEntry(domain=DOMAIN, unique_id=PLUG_MAC, data=USER_INPUT)
    entry.add_to_hass(hass)
    result = await entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "reconfigure"

    new_input = {"host": "192.168.1.80", "port": 20003}
    udp_client.receive_error = TimeoutError()
    result = await hass.config_entries.flow.async_configure(result["flow_id"], new_input)
    assert result["errors"] == {"base": "cannot_connect"}

    udp_client.receive_error = None
    result = await hass.config_entries.flow.async_configure(result["flow_id"], new_input)
    assert result["reason"] == "reconfigure_successful"
    assert entry.data == new_input


async def test_reconfigure_rejects_another_plug(hass: HomeAssistant, udp_client: UdpClientStub) -> None:
    """Test that an entry cannot be moved to another plug."""

    entry = MockConfigEntry(domain=DOMAIN, unique_id=PLUG_MAC, data=USER_INPUT)
    entry.add_to_hass(hass)
    udp_client.frame = SmartPlugFrame.from_raw_data(build_frame(mac_address="68:c6:3a:00:00:01"))

    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["reason"] == "wrong_device"


async def test_options(hass: HomeAssistant, config_entry: MockConfigEntry) -> None:
    """Test that the log level can be changed."""

    await hass.config_entries.async_setup(config_entry.entry_id)
    result = await hass.config_entries.options.async_init(config_entry.entry_id)
    assert result["type"] is FlowResultType.FORM

    result = await hass.config_entries.options.async_configure(result["flow_id"], {"log_level": "debug"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert config_entry.options == {"log_level": "debug"}
