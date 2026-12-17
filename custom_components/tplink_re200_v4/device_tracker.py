"""Optional local device tracking for clients reported by the extender."""

from __future__ import annotations

from typing import Any

from homeassistant.components.device_tracker import ScannerEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_TRACK_CLIENTS, DEFAULT_TRACK_CLIENTS


def _normalize_mac(value: Any) -> str:
    return str(value).lower().replace(":", "").replace("-", "")


async def async_setup_entry(hass, entry, async_add_entities):
    _api, coordinator = entry.runtime_data
    if not entry.options.get(CONF_TRACK_CLIENTS, DEFAULT_TRACK_CLIENTS):
        return

    known: set[str] = set()

    def add_new_clients() -> None:
        entities = []
        for client in coordinator.data.get("clients", []):
            mac = _normalize_mac(client.get("mac"))
            if not mac or mac in known:
                continue
            known.add(mac)
            entities.append(ExtenderClientTracker(coordinator, entry, mac))
        if entities:
            async_add_entities(entities)

    add_new_clients()
    entry.async_on_unload(coordinator.async_add_listener(add_new_clients))


class ExtenderClientTracker(CoordinatorEntity, ScannerEntity):
    """A read-only tracker for one client reported by the extender."""

    _attr_entity_registry_enabled_default = True

    def __init__(self, coordinator, entry, mac: str) -> None:
        super().__init__(coordinator)
        self._client_mac = mac
        self._attr_unique_id = f"{entry.entry_id}_client_{mac}"

    def _client(self) -> dict[str, Any] | None:
        for client in self.coordinator.data.get("clients", []):
            if _normalize_mac(client.get("mac")) == self._client_mac:
                return client
        return None

    @property
    def mac_address(self) -> str:
        return self._client_mac

    @property
    def ip_address(self) -> str | None:
        client = self._client()
        return (client or {}).get("ipaddr") or (client or {}).get("ip")

    @property
    def hostname(self) -> str | None:
        client = self._client()
        return (client or {}).get("name")

    @property
    def is_connected(self) -> bool:
        return self._client() is not None
