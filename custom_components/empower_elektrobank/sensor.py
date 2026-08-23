"""Sensor entities for Empower ElektroBank."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfPower
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import ElektrobankData
from .const import DOMAIN, MANUFACTURER, MODEL
from .coordinator import ElektrobankCoordinator


@dataclass(frozen=True, kw_only=True)
class ElektrobankSensorDescription(SensorEntityDescription):
    """Describe an ElektroBank sensor."""

    value_fn: Callable[[ElektrobankData], StateType]


SENSORS: tuple[ElektrobankSensorDescription, ...] = (
    ElektrobankSensorDescription(
        key="battery_soc",
        translation_key="battery_soc",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=lambda data: data.battery_soc,
    ),
    ElektrobankSensorDescription(
        key="house_power",
        translation_key="house_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: data.house_power,
    ),
    ElektrobankSensorDescription(
        key="solar_power",
        translation_key="solar_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: data.solar_power,
    ),
    ElektrobankSensorDescription(
        key="battery_power",
        translation_key="battery_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: data.battery_power,
    ),
    ElektrobankSensorDescription(
        key="grid_power",
        translation_key="grid_power",
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
        value_fn=lambda data: data.grid_power,
    ),
    ElektrobankSensorDescription(
        key="battery_mode",
        translation_key="battery_mode",
        icon="mdi:battery-sync",
        value_fn=lambda data: data.battery_mode,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up ElektroBank sensors."""
    coordinator: ElektrobankCoordinator = entry.runtime_data
    host = coordinator.api.host
    identity = entry.unique_id or host
    async_add_entities(
        ElektrobankSensor(coordinator, identity, host, description)
        for description in SENSORS
    )


class ElektrobankSensor(CoordinatorEntity[ElektrobankCoordinator], SensorEntity):
    """A read-only ElektroBank sensor."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: ElektrobankCoordinator,
        identity: str,
        host: str,
        description: ElektrobankSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{identity}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, identity)},
            manufacturer=MANUFACTURER,
            model=MODEL,
            name=MODEL,
            configuration_url=f"http://{host}",
        )

    @property
    def native_value(self) -> StateType:
        """Return the latest value."""
        return self.entity_description.value_fn(self.coordinator.data)
