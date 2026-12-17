"""Offline tests using anonymized API responses."""

import json
from pathlib import Path

from custom_components.tplink_re200_v4.api import READ_FORMS, _safe_error, build_device_data
from custom_components.tplink_re200_v4.const import DEFAULT_TRACK_CLIENTS, get_configuration_url
from custom_components.tplink_re200_v4.device_tracker import _normalize_mac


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
        ("admin/firmware", "upgrade"): load("firmware"),
        ("admin/ledgeneral", "setting"): {"enable": "on"},
        ("admin/ledpm", "setting"): {"enable": "on", "time_start": "22:00", "time_end": "07:00"},
        ("admin/wireless", "wireless_2g"): {"enable": "on"},
        ("admin/wireless", "wireless_5g"): {"enable": "off"},
    }
    data = build_device_data(responses)
    assert data["identity"] == "TEST-DEVICE-PRIMARY"
    assert data["clients_total"] == 3
    assert data["clients_24ghz"] == 2
    assert data["clients_5ghz"] == 1
    assert data["rssi_24ghz"] == -55
    assert data["rssi_5ghz"] == -61
    assert data["signal_quality_24ghz"] == 72
    assert data["signal_quality_5ghz"] == 64
    assert data["high_speed"] is False
    assert data["onemesh"] is True
    assert data["firmware_version"] == "1.0.8 Build 20210916 Rel. 59255"
    assert data["hardware_version"] == "V4"
    assert data["led_enabled"] is True
    assert data["led_schedule_enabled"] is True
    assert data["led_schedule_start"] == "22:00"
    assert data["led_schedule_end"] == "07:00"
    assert data["wifi_24_enabled"] is True
    assert data["wifi_5_enabled"] is False


def test_safe_error_redacts_network_identifiers():
    private_ip = "192" + ".168.100.63"
    mac = "aa" + ":bb:cc:dd:ee:ff"
    error = _safe_error(RuntimeError(f"http://{private_ip}/;stok=secret-token peer {mac}"))

    assert private_ip not in error
    assert mac not in error
    assert "secret-token" not in error


def test_firmware_endpoint_and_configuration_url_are_supported():
    assert ("admin/firmware", "upgrade") in READ_FORMS
    assert not any(form == "uptime" for _module, form in READ_FORMS)
    assert get_configuration_url("192.0.2.10") == "http://192.0.2.10"
    assert get_configuration_url("http://192.0.2.10/") == "http://192.0.2.10"
    assert DEFAULT_TRACK_CLIENTS is False
    assert _normalize_mac("aa-bb-cc-dd-ee-ff") == "aabbccddeeff"


def test_read_only_led_forms_are_declared_from_the_web_ui():
    assert ("admin/ledgeneral", "setting") in READ_FORMS
    assert ("admin/ledpm", "setting") in READ_FORMS

