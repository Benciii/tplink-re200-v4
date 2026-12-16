"""Constants for TP-Link RE200 V4."""

from homeassistant.const import Platform

DOMAIN = "tplink_re200_v4"
NAME = "TP-Link RE200 V4"
VERSION = "0.1.1"
CONF_HOST = "host"
CONF_PASSWORD = "password"
CONF_SCAN_INTERVAL = "scan_interval"
DEFAULT_SCAN_INTERVAL = 60
MIN_SCAN_INTERVAL = 15
TIMEOUT = 15
PLATFORMS = (Platform.SENSOR, Platform.BINARY_SENSOR)

