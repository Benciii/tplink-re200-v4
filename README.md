# TP-Link RE200 V4

Experimental local Home Assistant custom integration for the TP-Link RE200
with hardware revision V4. It was developed and tested specifically against
firmware `1.0.8 Build 20210916 Rel. 59255`.

Support for other hardware revisions, firmware versions, or TP-Link models has
not been verified.

## Features

- Local HTTP API communication with RSA-1024 PKCS#1 v1.5 authentication.
- Reused authentication session with automatic re-authentication after expiry.
- Config Flow for the extender address and local password.
- DataUpdateCoordinator with a default 60-second polling interval.
- Configurable polling interval through Options Flow.
- Device Registry support with a stable identity based on the extender MAC.
- Read-only sensors for clients, RSSI, channels, SSIDs, operating mode, firmware version, and hardware version.
- Read-only signal quality percentage sensors for 2.4 GHz and 5 GHz.
- Read-only binary sensors for Internet, band connectivity, High Speed, OneMesh, LED state, and LED night-mode scheduling.
- Read-only LED schedule start/end sensors.
- Local API latency and last successful communication sensors.
- Native switches for verified local LED, LED schedule, High Speed, OneMesh, and Wi-Fi band controls. They are disabled by default.
- A native restart button, disabled by default.
- Optional local client Device Tracker, disabled by default.
- Risky write entities are disabled by default and use only endpoint/payload combinations verified from the device web UI.

This project is experimental. The next unreleased version is `0.4.0`.

The tested firmware does not expose a verified uptime value through the local
read-only API, so this version does not create an uptime sensor.

The web UI exposes local write endpoints for LED control, night mode, LED
scheduling, reboot, High Speed, Wi-Fi bands, transmit power, and OneMesh. The
verified controls above are available as disabled-by-default HA entities.
Transmit-power control and firmware availability checks remain unavailable;
firmware checks use cloud-account endpoints. CPU, RAM, temperature, uptime,
connection speed, RX/TX traffic, and Ethernet link speed were not present in
the verified local responses and are not fabricated.

## HACS installation

1. Open **HACS → Integrations**.
2. Open the **⋮** menu and select **Custom repositories**.
3. Add `https://github.com/Benciii/tplink-re200-v4` as an **Integration**.
4. Install **TP-Link RE200 V4** and restart Home Assistant.
5. Go to **Settings → Devices & services → Add integration**.
6. Select **TP-Link RE200 V4**, then enter the extender IP address and local password.

The polling interval can be changed through **Configure** on the integration's
config entry.

## Development

```bash
python -m pytest -q
```

