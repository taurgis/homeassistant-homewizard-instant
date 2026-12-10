"""Base entity for the HomeWizard Instant integration."""

from __future__ import annotations

from typing import Any, cast

from homeassistant.core import callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import HWEnergyDeviceUpdateCoordinator


def meter_identifier(serial: str) -> tuple[str, str]:
    """Return the device registry identifier for a P1 meter serial."""
    return (DOMAIN, f"{DOMAIN}_{serial}")


def _device_info_field(info: DeviceInfo, key: str) -> Any:
    """Return one device info field.

    Home Assistant 2026.8 still builds ``DeviceInfo`` as a dict, so the value
    lives under a plain string key. From 2026.11 it is a dataclass, and reading
    it with ``[]`` is deprecated until that access is removed in 2027.12.
    """
    if isinstance(info, dict):
        values = cast(dict[str, Any], info)
        return values[key]
    return getattr(info, key)


def meter_device_info(coordinator: HWEnergyDeviceUpdateCoordinator) -> DeviceInfo:
    """Return device info for the P1 meter itself."""
    device = coordinator.data.device
    manufacturer = "HomeWizard"
    sw_version = device.firmware_version
    model_id = device.product_type
    model = f"{device.model_name} (Instant)"
    serial_number = device.serial
    if serial_number is None:
        return DeviceInfo(
            manufacturer=manufacturer,
            sw_version=sw_version,
            model_id=model_id,
            model=model,
            serial_number=serial_number,
        )

    # Keyword construction works for the TypedDict on Home Assistant 2026.8 and
    # for the dataclass on later releases. The identifier is DOMAIN-prefixed so
    # it does not collide with the official integration. The MAC-style connection
    # lets DHCP registered_devices discovery map this meter.
    return DeviceInfo(
        manufacturer=manufacturer,
        sw_version=sw_version,
        model_id=model_id,
        model=model,
        serial_number=serial_number,
        identifiers={meter_identifier(serial_number)},
        connections={(CONNECTION_NETWORK_MAC, serial_number)},
    )


@callback
def ensure_meter_device_id(coordinator: HWEnergyDeviceUpdateCoordinator) -> str | None:
    """Return the P1 meter's device id, creating the device when it is missing.

    Child devices must link with ``via_device_id``. That id only exists after the
    parent is in the device registry, so external meters register the parent first.
    """
    serial = coordinator.data.device.serial
    if serial is None:
        return None

    hass = coordinator.hass
    entry_id = coordinator.config_entry.entry_id
    identifier = meter_identifier(serial)
    registry = dr.async_get(hass)
    if registry.async_get_device_by_identifier(identifier, entry_id) is None:
        info = meter_device_info(coordinator)
        registry.async_get_or_create(
            config_entry_id=entry_id,
            identifiers=_device_info_field(info, "identifiers"),
            connections=_device_info_field(info, "connections"),
            manufacturer=_device_info_field(info, "manufacturer"),
            sw_version=_device_info_field(info, "sw_version"),
            model_id=_device_info_field(info, "model_id"),
            model=_device_info_field(info, "model"),
            serial_number=_device_info_field(info, "serial_number"),
        )

    return dr.async_get_device_id_by_identifier(hass, identifier, config_entry_id=entry_id)


class HomeWizardEntity(CoordinatorEntity[HWEnergyDeviceUpdateCoordinator]):
    """Defines a HomeWizard entity."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: HWEnergyDeviceUpdateCoordinator) -> None:
        """Initialize the HomeWizard entity."""
        super().__init__(coordinator)
        self._attr_device_info = meter_device_info(coordinator)
