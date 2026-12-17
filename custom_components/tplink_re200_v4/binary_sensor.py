"""Binary sensors exposed by the extender."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorEntityDescription
from homeassistant.const import CONF_HOST
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, get_configuration_url


@dataclass(frozen=True, kw_only=True)
class ExtenderBinaryDescription(BinarySensorEntityDescription):
    key: str


BINARY_SENSORS = (
    ExtenderBinaryDescription(key="internet_connected", translation_key="internet_connected", device_class="connectivity"),
    ExtenderBinaryDescription(key="connected_24ghz", translation_key="connected_24ghz", device_class="connectivity"),
    ExtenderBinaryDescription(key="connected_5ghz", translation_key="connected_5ghz", device_class="connectivity"),
    ExtenderBinaryDescription(key="high_speed", translation_key="high_speed", icon="mdi:speedometer"),
    ExtenderBinaryDescription(key="onemesh", translation_key="onemesh", icon="mdi:mesh"),
    ExtenderBinaryDescription(key="led_enabled", translation_key="led_enabled", icon="mdi:led-on"),
    ExtenderBinaryDescription(key="led_schedule_enabled", translation_key="led_schedule_enabled", icon="mdi:calendar-clock"),
)


async def async_setup_entry(hass, entry, async_add_entities):
    _api, coordinator = entry.runtime_data
    async_add_entities(ExtenderBinarySensor(coordinator, entry, description) for description in BINARY_SENSORS)


class ExtenderBinarySensor(CoordinatorEntity, BinarySensorEntity):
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
    def is_on(self):
        return self.coordinator.data.get(self.entity_description.key)

