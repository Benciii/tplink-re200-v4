"""TP-Link RE200 V4 integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .api import TPLinkExtenderApi, TPLinkExtenderError
from .const import CONF_PASSWORD, CONF_SCAN_INTERVAL, CONF_HOST, DEFAULT_SCAN_INTERVAL, PLATFORMS
from .coordinator import TPLinkExtenderCoordinator


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up the integration."""
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    api = TPLinkExtenderApi(entry.data[CONF_HOST], entry.data[CONF_PASSWORD])
    coordinator = TPLinkExtenderCoordinator(
        hass,
        api,
        entry,
        entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
    )
    try:
        await coordinator.async_config_entry_first_refresh()
    except TPLinkExtenderError as err:
        await api.async_close()
        raise ConfigEntryNotReady(str(err)) from err

    entry.runtime_data = (api, coordinator)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded and entry.runtime_data:
        api, _coordinator = entry.runtime_data
        await api.async_close()
    return unloaded


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)

