"""Standalone tests for the optional local client Device Tracker."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from custom_components.tplink_re200_v4.device_tracker import (
    ExtenderClientTracker,
    async_setup_entry,
)


class FakeCoordinator:
    def __init__(self, clients):
        self.data = {"clients": clients}
        self.listeners = []

    def async_add_listener(self, listener):
        self.listeners.append(listener)
        return lambda: None


def client(mac_suffix: str, name: str, ip_suffix: str) -> dict[str, str]:
    return {
        "mac": "aa:bb:cc:dd:ee:" + mac_suffix,
        "name": name,
        "ipaddr": "198.51.100." + ip_suffix,
        "type": "2.4GHz",
    }


def make_entry(coordinator, enabled: bool):
    return SimpleNamespace(
        entry_id="entry-1",
        options={"track_clients": enabled},
        runtime_data=(None, coordinator),
        async_on_unload=lambda callback: None,
    )


@pytest.mark.asyncio
async def test_tracker_is_disabled_by_default_and_can_be_enabled():
    coordinator = FakeCoordinator([client("01", "Living Room TV", "10")])
    added = []

    await async_setup_entry(None, make_entry(coordinator, False), added.extend)
    assert added == []

    enabled_added = []
    await async_setup_entry(None, make_entry(coordinator, True), enabled_added.extend)
    assert len(enabled_added) == 1
    assert enabled_added[0].is_connected is True


@pytest.mark.asyncio
async def test_tracker_connection_transitions_and_api_failure():
    tracked = client("02", "Kitchen Speaker", "11")
    coordinator = FakeCoordinator([tracked])
    entry = make_entry(coordinator, True)
    tracker = ExtenderClientTracker(coordinator, entry, "aabbccddee02")

    assert tracker.is_connected is True
    assert tracker.ip_address == "198.51.100.11"
    assert tracker.hostname == "Kitchen Speaker"

    coordinator.data = {"clients": []}
    assert tracker.is_connected is False

    coordinator.data = {"clients": [tracked]}
    assert tracker.is_connected is True

    # A failed coordinator refresh retains the last valid snapshot; it must not
    # manufacture an offline state from an unavailable API response.
    coordinator.data = {"clients": [tracked]}
    coordinator.last_update_success = False
    assert tracker.is_connected is True


@pytest.mark.asyncio
async def test_tracker_deduplicates_clients_across_coordinator_updates():
    first = client("03", "Office Laptop", "12")
    second = client("04", "Tablet", "13")
    coordinator = FakeCoordinator([first])
    entry = make_entry(coordinator, True)
    added = []

    await async_setup_entry(None, entry, added.extend)
    assert len(added) == 1

    coordinator.data = {"clients": [first, second]}
    coordinator.listeners[0]()
    assert len(added) == 2

    coordinator.listeners[0]()
    assert len(added) == 2
    assert len({entity.unique_id for entity in added}) == 2


@pytest.mark.asyncio
async def test_sensitive_client_fields_are_only_exposed_when_opted_in():
    coordinator = FakeCoordinator([client("05", "Bedroom Phone", "14")])
    disabled = []
    await async_setup_entry(None, make_entry(coordinator, False), disabled.extend)
    assert disabled == []

    enabled = []
    await async_setup_entry(None, make_entry(coordinator, True), enabled.extend)
    assert enabled[0].hostname == "Bedroom Phone"
    assert enabled[0].mac_address == "aabbccddee05"
