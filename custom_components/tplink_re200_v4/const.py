"""Constants for TP-Link RE200 V4."""

from homeassistant.const import Platform

DOMAIN = "tplink_re200_v4"
NAME = "TP-Link RE200 V4"
VERSION = "0.2.0"
CONF_HOST = "host"
CONF_PASSWORD = "password"
CONF_SCAN_INTERVAL = "scan_interval"
DEFAULT_SCAN_INTERVAL = 60
MIN_SCAN_INTERVAL = 15
TIMEOUT = 15
PLATFORMS = (Platform.SENSOR, Platform.BINARY_SENSOR)


def get_configuration_url(host: str) -> str:
    """Return the local web UI URL for the configured extender host."""
    normalized = host.strip().rstrip("/")
    return normalized if normalized.startswith(("http://", "https://")) else f"http://{normalized}"

