"""Offline tests using anonymized API responses."""

import json
from pathlib import Path

from custom_components.tplink_re200_v4.api import build_device_data


FIXTURES = Path(__file__).parent / "fixtures"


def load(name):
    return json.loads((FIXTURES / f"{name}.json").read_text())


def test_build_device_data():
    responses = {
        ("admin/status", "repeater"): load("repeater"),
        ("admin/status", "rootAP"): load("root_ap"),
        ("admin/status", "device"): load("device"),
        ("admin/high_speed", "settings"): load("high_speed"),
        ("admin/one_mesh", "mesh_info"): load("mesh"),
        ("admin/system", "sysmode"): load("system"),
    }
    data = build_device_data(responses)
    assert data["identity"] == "TEST-DEVICE-PRIMARY"
    assert data["clients_total"] == 3
    assert data["clients_24ghz"] == 2
    assert data["clients_5ghz"] == 1
    assert data["rssi_24ghz"] == -55
    assert data["rssi_5ghz"] == -61
    assert data["high_speed"] is False
    assert data["onemesh"] is True

