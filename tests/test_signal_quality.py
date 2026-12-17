"""Standalone tests for signal-quality normalization."""

from custom_components.tplink_re200_v4.api import build_device_data


def snapshot(root_ap):
    return build_device_data({("admin/status", "rootAP"): root_ap})


def test_valid_string_percentages_are_numeric():
    data = snapshot({"ap_signal_24g": "72", "ap_signal_5g": "64.5"})
    assert data["signal_quality_24ghz"] == 72
    assert data["signal_quality_5ghz"] == 64.5


def test_missing_and_invalid_percentages_are_unknown():
    data = snapshot({"ap_signal_24g": "unknown", "ap_signal_5g": None})
    assert data["signal_quality_24ghz"] is None
    assert data["signal_quality_5ghz"] is None
def test_out_of_range_percentages_are_unknown():
    data = snapshot({"ap_signal_24g": "-1", "ap_signal_5g": "101"})
    assert data["signal_quality_24ghz"] is None
    assert data["signal_quality_5ghz"] is None
