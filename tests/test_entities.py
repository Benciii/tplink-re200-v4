"""Tests for stable entity descriptions and translated names."""

import json
from pathlib import Path

from custom_components.tplink_re200_v4.binary_sensor import BINARY_SENSORS
from custom_components.tplink_re200_v4.button import RESTART
from custom_components.tplink_re200_v4.sensor import SENSORS
from custom_components.tplink_re200_v4.switch import SWITCHES


ROOT = Path(__file__).parents[1]


def test_entity_keys_and_unique_id_suffixes_are_unchanged():
    assert [description.key for description in SENSORS] == [
        "clients_total",
        "clients_24ghz",
        "clients_5ghz",
        "rssi_24ghz",
        "rssi_5ghz",
        "channel_24ghz",
        "channel_5ghz",
        "ssid_24ghz",
        "ssid_5ghz",
        "mode",
        "firmware_version",
        "hardware_version",
        "signal_quality_24ghz",
        "signal_quality_5ghz",
        "led_schedule_start",
        "led_schedule_end",
        "api_latency_ms",
        "last_successful_communication",
    ]
    assert [description.key for description in BINARY_SENSORS] == [
        "internet_connected",
        "connected_24ghz",
        "connected_5ghz",
        "high_speed",
        "onemesh",
        "led_enabled",
        "led_schedule_enabled",
    ]
    assert all(description.translation_key == description.key for description in (*SENSORS, *BINARY_SENSORS))
    assert [description.key for description in SWITCHES] == [
        "led_enabled",
        "led_schedule_enabled",
        "high_speed",
        "onemesh",
        "wifi_24_enabled",
        "wifi_5_enabled",
    ]
    assert RESTART.translation_key == "restart"
    assert all(description.entity_registry_enabled_default is False for description in SWITCHES)
    assert RESTART.entity_registry_enabled_default is False


def test_entity_translations_are_complete_and_distinct():
    expected = {
        "sensor": [description.key for description in SENSORS],
        "binary_sensor": [description.key for description in BINARY_SENSORS],
        "switch": [description.key for description in SWITCHES],
        "button": [RESTART.key],
    }
    for language in ("en", "sk"):
        translations = json.loads(
            (ROOT / "custom_components/tplink_re200_v4/translations" / f"{language}.json").read_text()
        )
        for platform, keys in expected.items():
            names = [translations["entity"][platform][key]["name"] for key in keys]
            assert len(names) == len(set(names))

