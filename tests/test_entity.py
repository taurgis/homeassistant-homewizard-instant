"""Tests for base entity."""

from __future__ import annotations

import logging
from pathlib import Path
import re
from types import SimpleNamespace
from unittest.mock import AsyncMock

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC

from custom_components.homewizard_instant.const import DOMAIN
from custom_components.homewizard_instant.coordinator import (
    HWEnergyDeviceUpdateCoordinator,
)
from custom_components.homewizard_instant.entity import (
    HomeWizardEntity,
    _device_info_field,
    ensure_meter_device_id,
    meter_device_info,
    meter_identifier,
)

_DEPRECATED_DEVICE_INFO_CONSTANTS = (
    "ATTR_CONFIGURATION_URL",
    "ATTR_CONNECTIONS",
    "ATTR_DEFAULT_NAME",
    "ATTR_HW_VERSION",
    "ATTR_IDENTIFIERS",
    "ATTR_MANUFACTURER",
    "ATTR_MODEL",
    "ATTR_MODEL_ID",
    "ATTR_SERIAL_NUMBER",
    "ATTR_SUGGESTED_AREA",
    "ATTR_SW_VERSION",
)

# Subscript writes and string-key reads are the calls Home Assistant 2026.12 warns
# about. The compatibility reader uses a cast dict, so it does not match these.
_FORBIDDEN_DEVICE_INFO_SNIPPETS = (
    'info["',
    "info['",
    "info[ATTR_",
    'device_info["',
    "device_info['",
    "_attr_device_info[",
    "**device_info",
)


def test_component_does_not_use_deprecated_device_info_apis() -> None:
    """Fail if the integration imports removed constants or indexes DeviceInfo."""
    root = Path(__file__).resolve().parents[1] / "custom_components" / "homewizard_instant"
    problems: list[str] = []
    for path in sorted(root.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        relative = path.relative_to(root.parents[1])
        for name in _DEPRECATED_DEVICE_INFO_CONSTANTS:
            if re.search(rf"\b{name}\b", text):
                problems.append(f"{relative} references {name}")
        for snippet in _FORBIDDEN_DEVICE_INFO_SNIPPETS:
            if snippet in text:
                problems.append(f"{relative} contains {snippet!r}")
    assert problems == []


def test_device_info_field_reads_attributes_when_not_a_mapping() -> None:
    """Dataclass device info is read by attribute, which is what 2026.11+ requires."""
    info = SimpleNamespace(manufacturer="HomeWizard")
    assert _device_info_field(info, "manufacturer") == "HomeWizard"  # type: ignore[arg-type]


async def test_entity_device_info_identifiers(
    hass, mock_config_entry, mock_combined_data, device_info_fields
):
    """Test entity uses DOMAIN-prefixed identifiers."""
    mock_config_entry.add_to_hass(hass)

    coordinator = HWEnergyDeviceUpdateCoordinator(hass, mock_config_entry, api=AsyncMock())
    coordinator.data = mock_combined_data

    entity = HomeWizardEntity(coordinator)

    identifiers = device_info_fields(entity.device_info)["identifiers"]
    assert (DOMAIN, f"{DOMAIN}_{mock_combined_data.device.serial}") in identifiers


async def test_entity_device_info_connections(
    hass, mock_config_entry, mock_combined_data, device_info_fields
):
    """Test entity registers MAC connection for DHCP registered_devices matching."""
    mock_config_entry.add_to_hass(hass)

    coordinator = HWEnergyDeviceUpdateCoordinator(hass, mock_config_entry, api=AsyncMock())
    coordinator.data = mock_combined_data

    entity = HomeWizardEntity(coordinator)

    connections = device_info_fields(entity.device_info)["connections"]
    assert (CONNECTION_NETWORK_MAC, mock_combined_data.device.serial) in connections


async def test_meter_device_info_and_registry_skip_deprecated_access(
    hass, mock_config_entry, mock_combined_data, caplog, device_info_fields
):
    """Building and registering the meter must not log a DeviceInfo deprecation."""
    mock_config_entry.add_to_hass(hass)
    coordinator = HWEnergyDeviceUpdateCoordinator(hass, mock_config_entry, api=AsyncMock())
    coordinator.data = mock_combined_data
    serial = mock_combined_data.device.serial

    caplog.set_level(logging.DEBUG)
    fields = device_info_fields(meter_device_info(coordinator))
    device_id = ensure_meter_device_id(coordinator)
    assert ensure_meter_device_id(coordinator) == device_id

    assert fields["identifiers"] == {meter_identifier(serial)}
    assert fields["connections"] == {(CONNECTION_NETWORK_MAC, serial)}
    assert fields["manufacturer"] == "HomeWizard"
    assert fields["model"] == "P1 Meter (Instant)"
    assert fields["model_id"] == "P1"
    assert fields["sw_version"] == "1.2.3"
    assert fields["serial_number"] == serial

    assert device_id is not None
    device = dr.async_get(hass).async_get(device_id)
    assert device is not None
    assert meter_identifier(serial) in device.identifiers
    assert (CONNECTION_NETWORK_MAC, serial) in device.connections
    assert device.manufacturer == "HomeWizard"
    assert device.model == "P1 Meter (Instant)"
    assert device.model_id == "P1"
    assert device.sw_version == "1.2.3"
    assert device.serial_number == serial
    deprecations = [
        record.getMessage()
        for record in caplog.records
        if "deprecated constant attr_" in record.getMessage().lower()
        or "deprecated as device infos are dataclasses" in record.getMessage().lower()
    ]
    assert deprecations == []


async def test_meter_without_serial_omits_identifier_and_connection(
    hass, mock_config_entry, mock_combined_data, device_info_fields
):
    """A meter with no serial is not registered and has no identifier or connection."""
    mock_config_entry.add_to_hass(hass)
    mock_combined_data.device.serial = None
    coordinator = HWEnergyDeviceUpdateCoordinator(hass, mock_config_entry, api=AsyncMock())
    coordinator.data = mock_combined_data

    fields = device_info_fields(meter_device_info(coordinator))
    assert "identifiers" not in fields
    assert "connections" not in fields
    assert fields["serial_number"] is None
    assert fields["manufacturer"] == "HomeWizard"
    assert ensure_meter_device_id(coordinator) is None
