"""Sensors exposed by the extender."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription
from homeassistant.const import CONF_HOST, PERCENTAGE
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, get_configuration_url


@dataclass(frozen=True, kw_only=True)
class ExtenderSensorDescription(SensorEntityDescription):
    key: str


SENSORS = (
    ExtenderSensorDescription(key="clients_total", translation_key="clients_total", icon="mdi:account-multiple"),
    ExtenderSensorDescription(key="clients_24ghz", translation_key="clients_24ghz", icon="mdi:wifi"),
    ExtenderSensorDescription(key="clients_5ghz", translation_key="clients_5ghz", icon="mdi:wifi"),
    ExtenderSensorDescription(key="rssi_24ghz", translation_key="rssi_24ghz", native_unit_of_measurement="dBm", icon="mdi:signal"),
    ExtenderSensorDescription(key="rssi_5ghz", translation_key="rssi_5ghz", native_unit_of_measurement="dBm", icon="mdi:signal"),
    ExtenderSensorDescription(key="channel_24ghz", translation_key="channel_24ghz", icon="mdi:radio-tower"),
    ExtenderSensorDescription(key="channel_5ghz", translation_key="channel_5ghz", icon="mdi:radio-tower"),
    ExtenderSensorDescription(key="ssid_24ghz", translation_key="ssid_24ghz", icon="mdi:wifi"),
    ExtenderSensorDescription(key="ssid_5ghz", translation_key="ssid_5ghz", icon="mdi:wifi"),
    ExtenderSensorDescription(key="mode", translation_key="mode", icon="mdi:access-point-network"),
    ExtenderSensorDescription(key="firmware_version", translation_key="firmware_version", icon="mdi:chip"),
    ExtenderSensorDescription(key="hardware_version", translation_key="hardware_version", icon="mdi:memory"),
    ExtenderSensorDescription(key="signal_quality_24ghz", translation_key="signal_quality_24ghz", native_unit_of_measurement=PERCENTAGE, icon="mdi:signal-cellular-3"),
    ExtenderSensorDescription(key="signal_quality_5ghz", translation_key="signal_quality_5ghz", native_unit_of_measurement=PERCENTAGE, icon="mdi:signal-cellular-3"),
    ExtenderSensorDescription(key="led_schedule_start", translation_key="led_schedule_start", icon="mdi:weather-sunset-up"),
    ExtenderSensorDescription(key="led_schedule_end", translation_key="led_schedule_end", icon="mdi:weather-sunset-down"),
    ExtenderSensorDescription(key="api_latency_ms", translation_key="api_latency_ms", native_unit_of_measurement="ms", icon="mdi:timer-outline"),
    ExtenderSensorDescription(key="last_successful_communication", translation_key="last_successful_communication", device_class=SensorDeviceClass.TIMESTAMP, icon="mdi:check-network"),
)


async def async_setup_entry(hass, entry, async_add_entities):
    _api, coordinator = entry.runtime_data
    async_add_entities(ExtenderSensor(coordinator, entry, description) for description in SENSORS)


class ExtenderSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, description):
        super().__init__(coordinator)
        self.entity_description = description
        identity = coordinator.data.get("identity") or entry.entry_id
        configuration_url = get_configuration_url(entry.data[CONF_HOST])
        self._attr_unique_id = f"{identity}_{description.key}".lower().replace(":", "").replace("-", "")
        self._attr_device_info = {
            "identifiers": {(DOMAIN, str(identity))},
            "name": "TP-Link RE200 V4",
            "manufacturer": "TP-Link",
            "model": "RE200 V4",
            "configuration_url": configuration_url,
        }

    @property
    def native_value(self):
        return self.coordinator.data.get(self.entity_description.key)

