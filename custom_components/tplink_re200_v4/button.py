"""Verified local restart button."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import CONF_HOST
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import TPLinkExtenderApi, TPLinkExtenderError
from .const import DOMAIN, get_configuration_url


RESTART = ButtonEntityDescription(key="restart", translation_key="restart", icon="mdi:restart", entity_registry_enabled_default=False)


async def async_setup_entry(hass, entry, async_add_entities):
    _api, coordinator = entry.runtime_data
    async_add_entities((ExtenderRestartButton(coordinator, entry),))


class ExtenderRestartButton(CoordinatorEntity, ButtonEntity):
    _attr_has_entity_name = True
    entity_description = RESTART

    def __init__(self, coordinator, entry):
        super().__init__(coordinator)
        identity = coordinator.data.get("identity") or entry.entry_id
        self._attr_unique_id = f"{identity}_restart".lower().replace(":", "").replace("-", "")
        self._attr_device_info = {
            "identifiers": {(DOMAIN, str(identity))},
            "name": "TP-Link RE200 V4",
            "manufacturer": "TP-Link",
            "model": "RE200 V4",
            "configuration_url": get_configuration_url(entry.data[CONF_HOST]),
        }

    async def async_press(self) -> None:
        api: TPLinkExtenderApi = self.coordinator.api
        try:
            await api.async_reboot()
        except TPLinkExtenderError as err:
            raise HomeAssistantError("The extender did not accept the restart request") from err
