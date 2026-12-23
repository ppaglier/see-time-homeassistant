"""End-to-end tests of the config, reconfigure and options flows."""

from collections.abc import Generator
from typing import Any
from unittest.mock import patch

import pytest
from homeassistant.config_entries import SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType, InvalidData
from pytest_homeassistant.common import MockConfigEntry

from custom_components.see_time.const import (
    CONF_DEVICE_POWER_OFF,
    CONF_DEVICE_POWER_ON,
    CONF_LOG_LEVEL,
    CONF_PASSWORD,
    CONF_USER_ID,
    DEFAULT_PORT,
    DOMAIN,
)
from custom_components.see_time.lib.domain.shared.exceptions import (
    SeeTimeAuthenticationException,
    SeeTimeConnectionException,
)
from custom_components.see_time.lib.domain.tests.frame_factory import (
    PLUG_DEVICE_ID,
    PLUG_IP,
    PLUG_MAC,
    build_frame,
)
from custom_components.see_time.lib.infrastructure.dtos.see_time.plug_frame_payload import PlugFramePayload
from custom_components.see_time.lib.infrastructure.providers.plug_state_listener_stub import (
    PlugStateListenerStub,
)

pytestmark = pytest.mark.e2e

# The data stored for a read-only plug, added from the discovery list.
READ_ONLY_DATA = {"host": PLUG_IP, "port": DEFAULT_PORT, "device_id": PLUG_DEVICE_ID}
# The same plug with its control credentials, and what the user types to add them.
CONTROL_DATA = {**READ_ONLY_DATA, CONF_PASSWORD: "test-password", CONF_USER_ID: 0x1A2B3C4D}
CREDENTIALS_INPUT = {CONF_USER_ID: "0x1a2b3c4d", CONF_PASSWORD: "test-password"}

CONTROLLER = "custom_components.see_time.config_flow.PlugControllerTcp"


@pytest.fixture(autouse=True)
def patch_client(udp_client: PlugStateListenerStub) -> Generator[None]:
    """Replace the UDP client, and skip the setup of the created entries."""
    with (
        patch("custom_components.see_time.config_flow.PlugStateListenerUdp", return_value=udp_client),
        patch("custom_components.see_time.async_setup_entry", return_value=True),
    ):
        yield


async def _start(hass: HomeAssistant) -> dict[str, Any]:
    """Start the user flow: the network is scanned, then a form is shown."""
    return dict(await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER}))


async def _configure(hass: HomeAssistant, flow_id: str, user_input: dict[str, Any]) -> dict[str, Any]:
    return dict(await hass.config_entries.flow.async_configure(flow_id, user_input))


# --- Discovery (user step) -------------------------------------------------


async def test_discovery_lists_the_plugs_and_creates_a_read_only_entry(hass: HomeAssistant) -> None:
    """Test that a plug picked from the discovery list is added, identified by its MAC address."""

    result = await _start(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await _configure(hass, result["flow_id"], {"plug": PLUG_MAC})
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "credentials"
    result = await _configure(hass, result["flow_id"], {})

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Prise connecté"
    assert result["data"] == READ_ONLY_DATA
    assert result["result"].unique_id == PLUG_MAC


async def test_discovery_requires_a_selection(hass: HomeAssistant) -> None:
    """Test that submitting without a plug and without the manual box keeps the form open."""

    result = await _start(hass)
    result = await _configure(hass, result["flow_id"], {})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "select_plug"}

    result = await _configure(hass, result["flow_id"], {"plug": PLUG_MAC})
    assert result["step_id"] == "credentials"
    result = await _configure(hass, result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_discovery_falls_back_to_manual_when_nothing_is_found(
    hass: HomeAssistant, udp_client: PlugStateListenerStub
) -> None:
    """Test that the manual step is shown when no plug broadcasts on the network."""

    udp_client.discovered = []
    result = await _start(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "manual"

    result = await _configure(hass, result["flow_id"], {"host": f" {PLUG_IP} "})
    assert result["step_id"] == "credentials"
    result = await _configure(hass, result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == READ_ONLY_DATA


async def test_discovery_manual_checkbox_opens_the_manual_step(hass: HomeAssistant) -> None:
    """Test that ticking the manual box opens the address form even when plugs were found."""

    result = await _start(hass)
    result = await _configure(hass, result["flow_id"], {"manual": True})
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "manual"

    result = await _configure(hass, result["flow_id"], {"host": PLUG_IP})
    assert result["step_id"] == "credentials"
    result = await _configure(hass, result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_discovery_falls_back_to_manual_when_the_port_is_busy(hass: HomeAssistant) -> None:
    """Test that the manual step is shown when discovery cannot bind the UDP port."""

    with patch("custom_components.see_time.config_flow.PlugStateListenerUdp") as client_class:
        client_class.return_value.discover.side_effect = OSError("busy")
        result = await _start(hass)

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "manual"


# --- Manual step -----------------------------------------------------------


@pytest.mark.parametrize(
    ("receive_error", "host", "expected_error"),
    [
        (TimeoutError(), PLUG_IP, "cannot_connect"),
        (OSError("in use"), PLUG_IP, "port_unavailable"),
        (RuntimeError("boom"), PLUG_IP, "unknown"),
        (None, "plug.local", "invalid_host"),
    ],
)
async def test_manual_step_errors(
    hass: HomeAssistant,
    udp_client: PlugStateListenerStub,
    receive_error: Exception | None,
    host: str,
    expected_error: str,
) -> None:
    """Test that each failure of the manual step shows its error, and that the user can try again."""

    udp_client.discovered = []
    result = await _start(hass)
    assert result["step_id"] == "manual"

    udp_client.receive_error = receive_error
    result = await _configure(hass, result["flow_id"], {"host": host})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": expected_error}

    udp_client.receive_error = None
    result = await _configure(hass, result["flow_id"], {"host": PLUG_IP})
    assert result["step_id"] == "credentials"
    result = await _configure(hass, result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_discovery_updates_the_address_of_a_known_plug(
    hass: HomeAssistant, udp_client: PlugStateListenerStub
) -> None:
    """Test that a plug whose IP address changed is not added twice."""

    entry = MockConfigEntry(domain=DOMAIN, unique_id=PLUG_MAC, data=READ_ONLY_DATA)
    entry.add_to_hass(hass)
    udp_client.state = PlugFramePayload.to_plug_state(build_frame(ip_address="192.168.1.80"))

    result = await _start(hass)
    result = await _configure(hass, result["flow_id"], {"plug": PLUG_MAC})

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert entry.data["host"] == "192.168.1.80"


# --- Reconfigure -----------------------------------------------------------


async def test_reconfigure(hass: HomeAssistant, udp_client: PlugStateListenerStub) -> None:
    """Test the reconfigure step: an error, then a new IP address."""

    entry = MockConfigEntry(domain=DOMAIN, unique_id=PLUG_MAC, data=READ_ONLY_DATA)
    entry.add_to_hass(hass)
    result = await entry.start_reconfigure_flow(hass)
    assert result["step_id"] == "reconfigure"

    udp_client.receive_error = TimeoutError()
    result = await _configure(hass, result["flow_id"], {"host": "192.168.1.80"})
    assert result["errors"] == {"base": "cannot_connect"}

    udp_client.receive_error = None
    udp_client.state = PlugFramePayload.to_plug_state(build_frame(ip_address="192.168.1.80"))
    result = await _configure(hass, result["flow_id"], {"host": "192.168.1.80"})
    assert result["reason"] == "reconfigure_successful"
    assert entry.data == {**READ_ONLY_DATA, "host": "192.168.1.80"}


async def test_reconfigure_keeps_the_control_credentials(
    hass: HomeAssistant, udp_client: PlugStateListenerStub
) -> None:
    """Test that the address can be updated without typing the password again: the user ID is filled in."""

    entry = MockConfigEntry(domain=DOMAIN, unique_id=PLUG_MAC, data=CONTROL_DATA)
    entry.add_to_hass(hass)
    udp_client.state = PlugFramePayload.to_plug_state(build_frame(ip_address="192.168.1.80"))

    result = await entry.start_reconfigure_flow(hass)
    with patch(CONTROLLER) as client_class:
        result = await _configure(
            hass, result["flow_id"], {"host": "192.168.1.80", CONF_USER_ID: "1a2b3c4d", CONF_PASSWORD: ""}
        )

    assert result["reason"] == "reconfigure_successful"
    assert entry.data == {**CONTROL_DATA, "host": "192.168.1.80"}
    client_class.assert_not_called()


async def test_reconfigure_adds_then_removes_the_credentials(hass: HomeAssistant) -> None:
    """Test that credentials can be added to a read-only plug, then cleared."""

    entry = MockConfigEntry(domain=DOMAIN, unique_id=PLUG_MAC, data=READ_ONLY_DATA)
    entry.add_to_hass(hass)

    result = await entry.start_reconfigure_flow(hass)
    with patch(CONTROLLER) as client_class:
        result = await _configure(hass, result["flow_id"], {"host": PLUG_IP, **CREDENTIALS_INPUT})
    assert result["reason"] == "reconfigure_successful"
    assert entry.data == CONTROL_DATA
    client_class.return_value.verify_credentials.assert_called_once_with(device_id=PLUG_DEVICE_ID)

    result = await entry.start_reconfigure_flow(hass)
    result = await _configure(hass, result["flow_id"], {"host": PLUG_IP})
    assert result["reason"] == "reconfigure_successful"
    assert entry.data == READ_ONLY_DATA


@pytest.mark.parametrize(
    ("verify_error", "expected_error"),
    [(SeeTimeAuthenticationException(), "invalid_auth"), (RuntimeError("boom"), "unknown")],
)
async def test_reconfigure_credential_errors(hass: HomeAssistant, verify_error: Exception, expected_error: str) -> None:
    """Test that refused credentials leave the entry unchanged."""

    entry = MockConfigEntry(domain=DOMAIN, unique_id=PLUG_MAC, data=CONTROL_DATA)
    entry.add_to_hass(hass)
    result = await entry.start_reconfigure_flow(hass)
    with patch(CONTROLLER) as client_class:
        client_class.return_value.verify_credentials.side_effect = verify_error
        result = await _configure(
            hass, result["flow_id"], {"host": PLUG_IP, CONF_USER_ID: "1a2b3c4d", CONF_PASSWORD: "wrong"}
        )
    assert result["errors"] == {"base": expected_error}
    assert entry.data == CONTROL_DATA


async def test_reconfigure_rejects_another_plug(hass: HomeAssistant, udp_client: PlugStateListenerStub) -> None:
    """Test that an entry cannot be moved to another plug."""

    entry = MockConfigEntry(domain=DOMAIN, unique_id=PLUG_MAC, data=READ_ONLY_DATA)
    entry.add_to_hass(hass)
    udp_client.state = PlugFramePayload.to_plug_state(build_frame(mac_address="68:c6:3a:00:00:01"))

    result = await entry.start_reconfigure_flow(hass)
    with patch(CONTROLLER) as client_class:
        result = await _configure(hass, result["flow_id"], {"host": PLUG_IP, **CREDENTIALS_INPUT})
    assert result["reason"] == "wrong_device"
    # The password must never be sent to another plug
    client_class.assert_not_called()


# --- Credentials step ------------------------------------------------------


async def test_credentials_enable_control(hass: HomeAssistant) -> None:
    """Test that the credentials entered when adding the plug are verified, then stored."""

    result = await _start(hass)
    result = await _configure(hass, result["flow_id"], {"plug": PLUG_MAC})
    with patch(CONTROLLER) as client_class:
        result = await _configure(hass, result["flow_id"], CREDENTIALS_INPUT)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == CONTROL_DATA
    assert client_class.call_args.kwargs["user_id"] == 0x1A2B3C4D
    client_class.return_value.verify_credentials.assert_called_once_with(device_id=PLUG_DEVICE_ID)


@pytest.mark.parametrize(
    ("user_input", "verify_error", "expected_error"),
    [
        ({CONF_PASSWORD: "test-password"}, None, "incomplete_credentials"),
        ({CONF_USER_ID: "1a2b3c4d"}, None, "incomplete_credentials"),
        ({CONF_PASSWORD: "test-password", CONF_USER_ID: "nothex"}, None, "invalid_user_id"),
        (CREDENTIALS_INPUT, SeeTimeAuthenticationException(), "invalid_auth"),
        (CREDENTIALS_INPUT, SeeTimeConnectionException(), "control_unreachable"),
        (CREDENTIALS_INPUT, RuntimeError("boom"), "unknown"),
    ],
)
async def test_credentials_errors(
    hass: HomeAssistant, user_input: dict[str, Any], verify_error: Exception | None, expected_error: str
) -> None:
    """Test that each credential problem shows its own error, and that the plug can still be added without them."""

    result = await _start(hass)
    result = await _configure(hass, result["flow_id"], {"plug": PLUG_MAC})
    with patch(CONTROLLER) as client_class:
        client_class.return_value.verify_credentials.side_effect = verify_error
        result = await _configure(hass, result["flow_id"], user_input)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": expected_error}

    result = await _configure(hass, result["flow_id"], {})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == READ_ONLY_DATA


# --- Options ---------------------------------------------------------------


async def _open_options(hass: HomeAssistant, entry: MockConfigEntry) -> dict[str, Any]:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    result = dict(await hass.config_entries.options.async_init(entry.entry_id))
    assert result["type"] is FlowResultType.FORM
    return result


async def test_options_leave_the_credentials_alone(hass: HomeAssistant) -> None:
    """Test that the options are saved, with their defaults, and never touch the credentials."""

    entry = MockConfigEntry(domain=DOMAIN, unique_id=PLUG_MAC, data=CONTROL_DATA)
    result = await _open_options(hass, entry)
    result = dict(await hass.config_entries.options.async_configure(result["flow_id"], {CONF_LOG_LEVEL: "debug"}))
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {CONF_LOG_LEVEL: "debug", CONF_DEVICE_POWER_OFF: 0.5, CONF_DEVICE_POWER_ON: 0.9}
    assert entry.data == CONTROL_DATA

    result = dict(await hass.config_entries.options.async_init(entry.entry_id))
    await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_DEVICE_POWER_OFF: 0.3, CONF_DEVICE_POWER_ON: 1.2}
    )
    assert entry.options == {CONF_LOG_LEVEL: "debug", CONF_DEVICE_POWER_OFF: 0.3, CONF_DEVICE_POWER_ON: 1.2}


@pytest.mark.parametrize("power", [-0.1, 10.1])
async def test_options_reject_an_impossible_power(hass: HomeAssistant, power: float) -> None:
    """Test that a negative or oversized power is refused."""

    entry = MockConfigEntry(domain=DOMAIN, unique_id=PLUG_MAC, data=READ_ONLY_DATA)
    result = await _open_options(hass, entry)
    with pytest.raises(InvalidData):
        await hass.config_entries.options.async_configure(result["flow_id"], {CONF_DEVICE_POWER_OFF: power})
