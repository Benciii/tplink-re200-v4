# Changelog

## 0.4.0 (unreleased)

- Added read-only LED state and LED night-mode schedule sensors using the local web UI forms.
- Added read-only LED schedule start/end sensors.
- Added local API latency and last successful communication sensors.
- Added disabled-by-default native switches for verified LED, LED schedule, High Speed, OneMesh, and Wi-Fi band controls.
- Added a disabled-by-default native restart button.
- Write operations verify the returned device state and surface communication failures to Home Assistant.
- Confirmed firmware availability checks use cloud-account endpoints and are not exposed.
- Documented unsupported runtime, traffic, CPU, memory, temperature, and Ethernet-speed fields.

## 0.3.0 (unreleased)

- Added an optional local client Device Tracker, disabled by default.
- Added read-only signal quality percentage sensors for both Wi-Fi bands.
- Documented unsupported write and firmware-update operations that were not verified through the local API.

## 0.2.0

- Added read-only firmware version and hardware version sensors from the supported firmware endpoint.
- Added the extender's local configuration URL to the Home Assistant Device Registry.
- Did not add an uptime sensor because the tested local API does not expose a verified uptime value.
- Added automated Gitleaks scanning in GitHub Actions.
- Improved diagnostic anonymization and runtime error redaction.
- Set a privacy-preserving GitHub noreply identity for future commits.

## 0.1.1

- Fixed entity naming by adding Home Assistant entity translations for English and Slovak.
- Kept all existing entity keys and `unique_id` values unchanged so existing entities are renamed in place.
- No communication protocol or device functionality changed.

## 0.1.0

- Initial experimental release for TP-Link RE200 V4.
