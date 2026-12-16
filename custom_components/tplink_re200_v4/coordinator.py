"""Coordinator for extender state."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import TPLinkExtenderApi, TPLinkExtenderError
from .const import DOMAIN


class TPLinkExtenderCoordinator(DataUpdateCoordinator[dict]):
    """Poll the six read-only API forms as one consistent snapshot."""

    def __init__(self, hass: HomeAssistant, api: TPLinkExtenderApi, entry: ConfigEntry, interval: int) -> None:
        self.api = api
        self.config_entry = entry
        super().__init__(
            hass,
            logger=__import__("logging").getLogger(__name__),
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=timedelta(seconds=interval),
        )

    async def _async_update_data(self) -> dict:
        try:
            return await self.api.async_get_data()
        except TPLinkExtenderError as err:
            raise UpdateFailed(str(err)) from err

