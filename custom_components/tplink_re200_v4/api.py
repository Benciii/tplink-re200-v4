"""Async, read-only local API for the TP-Link RE200 V4 web UI."""

from __future__ import annotations

import asyncio
import json
import re
import time
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote, urlencode

import aiohttp
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from .const import TIMEOUT

READ_FORMS = (
    ("admin/status", "repeater"),
    ("admin/status", "rootAP"),
    ("admin/status", "device"),
    ("admin/high_speed", "settings"),
    ("admin/one_mesh", "mesh_info"),
    ("admin/system", "sysmode"),
    ("admin/firmware", "upgrade"),
    ("admin/ledgeneral", "setting"),
    ("admin/ledpm", "setting"),
    ("admin/wireless", "wireless_2g"),
    ("admin/wireless", "wireless_5g"),
)

_IP_RE = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])")
_MAC_RE = re.compile(r"(?<![\w])(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}(?![\w])", re.I)


class TPLinkExtenderError(Exception):
    """Base API error."""


class TPLinkExtenderAuthError(TPLinkExtenderError):
    """Authentication failed."""


class TPLinkExtenderConnectionError(TPLinkExtenderError):
    """Transport or device response error."""


class TPLinkExtenderHttpError(TPLinkExtenderConnectionError):
    """HTTP response error, retained so an expired session can be retried."""

    def __init__(self, status: int) -> None:
        super().__init__(f"HTTP {status}")
        self.status = status


def _safe_error(error: Exception) -> str:
    message = re.sub(r"(;stok=)[^/?]+", r"\1<redacted>", str(error), flags=re.I)
    message = _MAC_RE.sub("<redacted-mac>", message)
    return _IP_RE.sub("<redacted-ip>", message)


def _as_percentage(value: Any) -> int | float | None:
    """Convert a valid 0-100 percentage without exposing malformed data."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not 0 <= number <= 100:
        return None
    return int(number) if number.is_integer() else number


def build_device_data(responses: dict[tuple[str, str], Any]) -> dict[str, Any]:
    """Normalize the read-only API responses into a HA-friendly snapshot."""
    repeater = responses.get(("admin/status", "repeater"), {}) or {}
    root_ap = responses.get(("admin/status", "rootAP"), {}) or {}
    clients = responses.get(("admin/status", "device"), []) or []
    high_speed = responses.get(("admin/high_speed", "settings"), {}) or {}
    mesh = responses.get(("admin/one_mesh", "mesh_info"), {}) or {}
    system = responses.get(("admin/system", "sysmode"), {}) or {}
    firmware = responses.get(("admin/firmware", "upgrade"), {}) or {}
    led = responses.get(("admin/ledgeneral", "setting"), {}) or {}
    led_schedule = responses.get(("admin/ledpm", "setting"), {}) or {}
    wireless_2g = responses.get(("admin/wireless", "wireless_2g"), {}) or {}
    wireless_5g = responses.get(("admin/wireless", "wireless_5g"), {}) or {}
    clients_24 = [client for client in clients if str(client.get("type", "")).lower() in ("2.4ghz", "2.4 ghz")]
    clients_5 = [client for client in clients if "5ghz" in str(client.get("type", "")).lower() or "5 ghz" in str(client.get("type", "")).lower()]
    return {
        "identity": repeater.get("repeater_mac_24g") or repeater.get("repeater_mac_5g"),
        "clients_total": len(clients),
        "clients_24ghz": len(clients_24),
        "clients_5ghz": len(clients_5),
        "clients": clients,
        "rssi_24ghz": root_ap.get("ap_rssi_24g"),
        "rssi_5ghz": root_ap.get("ap_rssi_5g"),
        "signal_quality_24ghz": _as_percentage(root_ap.get("ap_signal_24g")),
        "signal_quality_5ghz": _as_percentage(root_ap.get("ap_signal_5g")),
        "channel_24ghz": repeater.get("repeater_channel_24g", root_ap.get("ap_channel_24g")),
        "channel_5ghz": repeater.get("repeater_channel_5g", root_ap.get("ap_channel_5g")),
        "ssid_24ghz": repeater.get("repeater_ssid_24g"),
        "ssid_5ghz": repeater.get("repeater_ssid_5g"),
        "mode": system.get("mode"),
        "firmware_version": firmware.get("firmware_version"),
        "hardware_version": firmware.get("hardware_version"),
        "internet_connected": repeater.get("internet_status") == "connected",
        "connected_24ghz": repeater.get("repeater_conn_24g") == "connected",
        "connected_5ghz": repeater.get("repeater_conn_5g") == "connected",
        "high_speed": high_speed.get("enable") == "on",
        "onemesh": mesh.get("mesh_enable") == "on",
        "led_enabled": led.get("enable") == "on",
        "led_schedule_enabled": led_schedule.get("enable") == "on",
        "led_schedule_start": led_schedule.get("time_start"),
        "led_schedule_end": led_schedule.get("time_end"),
        "wifi_24_enabled": wireless_2g.get("enable") == "on",
        "wifi_5_enabled": wireless_5g.get("enable") == "on",
    }


class TPLinkExtenderApi:
    """Stateful, read-only API client with session reuse and serialized login."""

    def __init__(self, host: str, password: str, timeout: int = TIMEOUT) -> None:
        self.base_url = f"http://{host.strip().rstrip('/')}"
        self.password = password
        self.timeout = aiohttp.ClientTimeout(total=timeout)
        self._session: aiohttp.ClientSession | None = None
        self._stok: str | None = None
        self._login_lock = asyncio.Lock()
        self._request_lock = asyncio.Lock()

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=self.timeout,
                cookie_jar=aiohttp.CookieJar(unsafe=True),
            )
        return self._session

    async def async_close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()
        self._session = None
        self._stok = None

    async def _post(self, path: str, form: dict[str, Any]) -> dict[str, Any]:
        session = await self._get_session()
        try:
            async with session.post(
                self.base_url + path,
                data=form,
                headers={
                    "Accept": "application/json, text/plain, */*",
                    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                    "Referer": self.base_url + "/",
                    "X-Requested-With": "XMLHttpRequest",
                },
            ) as response:
                if response.status >= 400:
                    raise TPLinkExtenderHttpError(response.status)
                try:
                    return await response.json(content_type=None)
                except (aiohttp.ContentTypeError, json.JSONDecodeError) as err:
                    raise TPLinkExtenderConnectionError("Invalid JSON response") from err
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise TPLinkExtenderConnectionError(_safe_error(err)) from err

    async def _login_locked(self) -> None:
        async with self._login_lock:
            if self._stok:
                return
            key_response = await self._post("/cgi-bin/luci/;stok=/login?form=login", {"operation": "read"})
            key_data = (key_response.get("data") or {}).get("password")
            if not key_response.get("success") or not isinstance(key_data, list) or len(key_data) != 2:
                raise TPLinkExtenderAuthError("RSA parameters were not returned")
            modulus, exponent = key_data
            if not re.fullmatch(r"[0-9a-fA-F]{256}", str(modulus)) or not re.fullmatch(r"[0-9a-fA-F]+", str(exponent)):
                raise TPLinkExtenderAuthError("Invalid RSA parameters")
            public_key = rsa.RSAPublicNumbers(int(exponent, 16), int(modulus, 16)).public_key()
            encrypted = public_key.encrypt(self.password.encode("utf-8"), padding.PKCS1v15()).hex()
            result = await self._post("/cgi-bin/luci/;stok=/login?form=login", {"operation": "login", "password": encrypted})
            stok = (result.get("data") or {}).get("stok")
            if not result.get("success") or not stok:
                raise TPLinkExtenderAuthError("Login failed; check the local password")
            self._stok = str(stok)

    def _endpoint_path(self, module: str, form: str) -> str:
        form_query = form if "&form=" in form else quote(form)
        return f"/cgi-bin/luci/;stok={quote(self._stok or '', safe='')}/{module}?form={form_query}"

    async def _read_one(self, module: str, form: str) -> Any:
        if not self._stok:
            await self._login_locked()
        path = self._endpoint_path(module, form)
        try:
            result = await self._post(path, {"operation": "read"})
        except TPLinkExtenderHttpError as err:
            if err.status not in (401, 403):
                raise
            self._stok = None
            await self._login_locked()
            path = self._endpoint_path(module, form)
            result = await self._post(path, {"operation": "read"})
        if result.get("success"):
            return result.get("data")
        if result.get("errorcode") in ("permission denied", "no permission", "timeout", "invalid token"):
            self._stok = None
            await self._login_locked()
            path = self._endpoint_path(module, form)
            retry = await self._post(path, {"operation": "read"})
            if retry.get("success"):
                return retry.get("data")
        raise TPLinkExtenderConnectionError(f"Read failed for {module}?form={form}")

    async def _write_one(self, module: str, form: str, values: dict[str, Any]) -> Any:
        """Write a web-UI-verified form and return its response data."""
        if not self._stok:
            await self._login_locked()
        path = self._endpoint_path(module, form)
        payload = {"operation": "write", **values}
        try:
            result = await self._post(path, payload)
        except TPLinkExtenderHttpError as err:
            if err.status not in (401, 403):
                raise
            self._stok = None
            await self._login_locked()
            path = self._endpoint_path(module, form)
            result = await self._post(path, payload)
        if result.get("success"):
            return result.get("data")
        if result.get("errorcode") in ("permission denied", "no permission", "timeout", "invalid token"):
            self._stok = None
            await self._login_locked()
            retry = await self._post(path, payload)
            if retry.get("success"):
                return retry.get("data")
        raise TPLinkExtenderConnectionError(f"Write failed for {module}?form={form}")

    async def async_set_led(self, enabled: bool) -> bool:
        await self._write_one("admin/ledgeneral", "setting", {"enable": "on" if enabled else "off"})
        state = await self._read_one("admin/ledgeneral", "setting")
        return bool(state and state.get("enable") == ("on" if enabled else "off"))

    async def async_set_led_schedule(self, enabled: bool) -> bool:
        current = await self._read_one("admin/ledpm", "setting") or {}
        values = {"enable": "on" if enabled else "off"}
        for field in ("time_start", "time_end"):
            if current.get(field) is not None:
                values[field] = current[field]
        await self._write_one("admin/ledpm", "setting", values)
        state = await self._read_one("admin/ledpm", "setting")
        return bool(state and state.get("enable") == values["enable"])

    async def async_set_high_speed(self, enabled: bool) -> bool:
        current = await self._read_one("admin/high_speed", "settings") or {}
        values = {key: current[key] for key in ("mode", "manual_type") if key in current}
        values["enable"] = "on" if enabled else "off"
        await self._write_one("admin/high_speed", "settings", values)
        state = await self._read_one("admin/high_speed", "settings")
        return bool(state and state.get("enable") == values["enable"])

    async def async_set_onemesh(self, enabled: bool) -> bool:
        current = await self._read_one("admin/one_mesh", "mesh_info") or {}
        values = dict(current)
        values["mesh_enable"] = "on" if enabled else "off"
        await self._write_one("admin/one_mesh", "mesh_info", values)
        state = await self._read_one("admin/one_mesh", "mesh_info")
        return bool(state and state.get("mesh_enable") == values["mesh_enable"])

    async def async_set_wifi_band(self, band: str, enabled: bool) -> bool:
        if band not in ("2g", "5g"):
            raise ValueError("Unsupported Wi-Fi band")
        source_form = "wireless_2g" if band == "2g" else "wireless_5g"
        source = await self._read_one("admin/wireless", source_form) or {}
        source["enable"] = "on" if enabled else "off"
        values: dict[str, Any] = {}
        for key, value in source.items():
            values[f"wireless_2g_{key}"] = value
            values[f"wireless_5g_{key}"] = value
        values["wireless_2g_hwmode"] = "bgn"
        values["wireless_5g_hwmode"] = "anac_5"
        await self._write_one("admin/wireless", "wireless_2g&form=wireless_5g", values)
        state = await self._read_one("admin/wireless", source_form)
        return bool(state and state.get("enable") == source["enable"])

    async def async_reboot(self) -> None:
        await self._write_one("admin/system", "reboot", {})

    async def async_get_data(self) -> dict[str, Any]:
        async with self._request_lock:
            started = time.perf_counter()
            responses: dict[tuple[str, str], Any] = {}
            for module, form in READ_FORMS:
                responses[(module, form)] = await self._read_one(module, form)
            data = build_device_data(responses)
            data["api_latency_ms"] = round((time.perf_counter() - started) * 1000, 1)
            data["last_successful_communication"] = datetime.now(timezone.utc)
            return data

