"""Verified local write controls for the extender."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import CONF_HOST
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import TPLinkExtenderApi, TPLinkExtenderError
from .const import DOMAIN, get_configuration_url


@dataclass(frozen=True, kw_only=True)
class ExtenderSwitchDescription(SwitchEntityDescription):
    key: str


SWITCHES = (
    ExtenderSwitchDescription(key="led_enabled", translation_key="led_enabled", icon="mdi:led-on", entity_registry_enabled_default=False),
    ExtenderSwitchDescription(key="led_schedule_enabled", translation_key="led_schedule_enabled", icon="mdi:calendar-clock", entity_registry_enabled_default=False),
    ExtenderSwitchDescription(key="high_speed", translation_key="high_speed", icon="mdi:speedometer", entity_registry_enabled_default=False),
    ExtenderSwitchDescription(key="onemesh", translation_key="onemesh", icon="mdi:mesh", entity_registry_enabled_default=False),
    ExtenderSwitchDescription(key="wifi_24_enabled", translation_key="wifi_24_enabled", icon="mdi:wifi", entity_registry_enabled_default=False),
    ExtenderSwitchDescription(key="wifi_5_enabled", translation_key="wifi_5_enabled", icon="mdi:wifi", entity_registry_enabled_default=False),
)


async def async_setup_entry(hass, entry, async_add_entities):
    _api, coordinator = entry.runtime_data
    async_add_entities(ExtenderSwitch(coordinator, entry, description) for description in SWITCHES)


class ExtenderSwitch(CoordinatorEntity, SwitchEntity):
    """A verified local write control, disabled by default for safety."""

    _attr_has_entity_name = True
    def __init__(self, coordinator, entry, description):
        super().__init__(coordinator)
        self.entity_description = description
        identity = coordinator.data.get("identity") or entry.entry_id
        self._attr_unique_id = f"{identity}_{description.key}".lower().replace(":", "").replace("-", "")
        self._attr_device_info = {
            "identifiers": {(DOMAIN, str(identity))},
            "name": "TP-Link RE200 V4",
            "manufacturer": "TP-Link",
            "model": "RE200 V4",
            "configuration_url": get_configuration_url(entry.data[CONF_HOST]),
        }

    @property
    def is_on(self):
        return bool(self.coordinator.data.get(self.entity_description.key))

    async def async_turn_on(self, **kwargs):
        await self._set_state(True)

    async def async_turn_off(self, **kwargs):
        await self._set_state(False)

    async def _set_state(self, enabled: bool) -> None:
        api: TPLinkExtenderApi = self.coordinator.api
        try:
            if self.entity_description.key == "led_enabled":
                confirmed = await api.async_set_led(enabled)
            elif self.entity_description.key == "led_schedule_enabled":
                confirmed = await api.async_set_led_schedule(enabled)
            elif self.entity_description.key == "high_speed":
                confirmed = await api.async_set_high_speed(enabled)
            elif self.entity_description.key == "onemesh":
                confirmed = await api.async_set_onemesh(enabled)
            elif self.entity_description.key == "wifi_24_enabled":
                confirmed = await api.async_set_wifi_band("2g", enabled)
            elif self.entity_description.key == "wifi_5_enabled":
                confirmed = await api.async_set_wifi_band("5g", enabled)
            else:
                raise HomeAssistantError("Unsupported extender switch")
        except (TPLinkExtenderError, ValueError) as err:
            raise HomeAssistantError("The extender did not accept the requested change") from err
        if not confirmed:
            raise HomeAssistantError("The extender state did not confirm the requested change")
        await self.coordinator.async_request_refresh()
