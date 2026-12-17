#!/usr/bin/env python3
"""Read-only diagnostic client for TP-Link RE200 V4 firmware 1.0.8."""

from __future__ import annotations

import argparse
import getpass
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from cryptography.hazmat.primitives.asymmetric import padding, rsa

READ_FORMS = (
    ("admin/status", "repeater"),
    ("admin/status", "rootAP"),
    ("admin/status", "device"),
    ("admin/high_speed", "settings"),
    ("admin/one_mesh", "mesh_info"),
    ("admin/system", "sysmode"),
    ("admin/firmware", "upgrade"),
)

_IP_RE = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])")
_MAC_RE = re.compile(r"(?<![\w])(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}(?![\w])", re.I)
_SECRET_KEY_RE = re.compile(r"stok|token|cookie|password|passwd|secret|sysauth", re.I)
_MAC_KEY_RE = re.compile(r"mac|bssid", re.I)
_SSID_KEY_RE = re.compile(r"ssid|network[_ -]?name|wifi[_ -]?name", re.I)
_SERIAL_KEY_RE = re.compile(r"serial|serial[_ -]?number|device[_ -]?id|^sn$", re.I)
_NAME_KEY_RE = re.compile(
    r"(?:client|device|host|hostname|station)[_ -]?(?:name|alias)?$|^(?:name|alias|description)$",
    re.I,
)


def anonymize_text(value: str) -> str:
    """Remove network and credential identifiers from diagnostic text."""
    value = re.sub(r"(;stok=)[^/?\s]+", r"\1<redacted>", value, flags=re.I)
    value = _MAC_RE.sub("<redacted-mac>", value)
    return _IP_RE.sub("<redacted-ip>", value)


def anonymize(value: Any, key: str | None = None) -> Any:
    """Anonymize sensitive fields and identifiers in an API response."""
    if key and _SECRET_KEY_RE.search(key):
        return "<redacted>"
    if key and _MAC_KEY_RE.search(key):
        return "<redacted-mac>"
    if key and _SSID_KEY_RE.search(key):
        return "<redacted-ssid>"
    if key and _SERIAL_KEY_RE.search(key):
        return "<redacted-serial>"
    if key and _NAME_KEY_RE.search(key):
        return "<redacted-name>"
    if isinstance(value, dict):
        return {field: anonymize(item, field) for field, item in value.items()}
    if isinstance(value, list):
        return [anonymize(item) for item in value]
    if isinstance(value, str):
        return anonymize_text(value)
    return value


def redact(value: Any) -> Any:
    """Backward-compatible alias for the diagnostic response sanitizer."""
    return anonymize(value)


def safe_error(exc: Exception) -> str:
    """Avoid leaking credentials or network identifiers in an error."""
    return anonymize_text(str(exc))


class ExtenderClient:
    def __init__(self, host: str, timeout: float = 15.0, debug: bool = False) -> None:
        self.base = f"http://{host.strip().rstrip('/')}"
        self.timeout = timeout
        self.debug = debug
        self.stok = ""
        # The firmware sets a sysauth cookie during login; retain it for reads.
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor())

    def request(self, method: str, path: str, data: bytes | None = None) -> bytes:
        request = urllib.request.Request(self.base + path, data=data, method=method, headers={
            "Accept": "application/json, text/plain, */*",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
            "Referer": self.base + "/",
            "X-Requested-With": "XMLHttpRequest",
        })
        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                result = response.read()
                self.debug_log(f"{method} {self._safe_path(path)} -> HTTP {response.status}, {len(result)} bytes")
                return result
        except urllib.error.HTTPError as exc:
            self.debug_log(f"{method} {self._safe_path(path)} -> HTTP {exc.code}")
            raise

    def debug_log(self, message: str) -> None:
        if self.debug:
            print(f"[debug] {message}", file=sys.stderr)

    def _safe_path(self, path: str) -> str:
        return anonymize_text(path)

    def get_login_key(self) -> rsa.RSAPublicKey:
        self.debug_log("auth step 1/4: requesting RSA parameters via login read callback")
        path = "/cgi-bin/luci/;stok=/login?form=login"
        body = urllib.parse.urlencode({"operation": "read"}).encode()
        payload = json.loads(self.request("POST", path, body))
        key_data = payload.get("data", {}).get("password")
        if not payload.get("success") or not isinstance(key_data, list) or len(key_data) != 2:
            raise RuntimeError("RSA parameters were not returned by the login read callback")
        modulus, exponent = key_data
        if not re.fullmatch(r"[0-9a-fA-F]{256}", str(modulus)) or not re.fullmatch(r"[0-9a-fA-F]+", str(exponent)):
            raise RuntimeError("Login callback returned an invalid RSA parameter shape")
        self.debug_log(f"auth step 2/4: RSA-1024 modulus received, exponent=0x{exponent}")
        return rsa.RSAPublicNumbers(int(exponent, 16), int(modulus, 16)).public_key()

    def login(self, password: str) -> None:
        key = self.get_login_key()
        self.debug_log("auth step 3/4: encrypting password with RSA PKCS#1 v1.5 (ciphertext omitted)")
        ciphertext = key.encrypt(password.encode(), padding.PKCS1v15())
        if len(ciphertext) != 128:
            raise RuntimeError("Unexpected RSA ciphertext length")
        body = urllib.parse.urlencode({"operation": "login", "password": ciphertext.hex()}).encode()
        payload = json.loads(self.request("POST", "/cgi-bin/luci/;stok=/login?form=login", body))
        if not payload.get("success") or not payload.get("data", {}).get("stok"):
            raise RuntimeError("Login failed")
        self.stok = payload["data"]["stok"]
        self.debug_log("auth step 4/4: login accepted; session token received (value omitted)")

    def read(self, module: str, form: str) -> Any:
        if not self.stok:
            raise RuntimeError("Not logged in")
        path = f"/cgi-bin/luci/;stok={urllib.parse.quote(self.stok, safe='')}/{module}?form={urllib.parse.quote(form)}"
        payload = json.loads(self.request("POST", path, b"operation=read"))
        if not payload.get("success", False):
            raise RuntimeError(f"Read failed for {module}?form={form}")
        return payload.get("data")


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only TP-Link RE200 diagnostic client")
    parser.add_argument("--host", required=True, help="extender IP address or hostname")
    parser.add_argument("--timeout", type=float, default=15.0)
    parser.add_argument("--debug", action="store_true", help="show safe authentication/request diagnostics")
    args = parser.parse_args()
    password = getpass.getpass("Extender local password: ")
    client = ExtenderClient(args.host, args.timeout, args.debug)
    try:
        client.login(password)
        for module, form in READ_FORMS:
            try:
                client.debug_log(f"read: {module}?form={form} (operation=read)")
                data = client.read(module, form)
            except (OSError, RuntimeError, ValueError) as exc:
                print(json.dumps({"endpoint": f"{module}?form={form}", "error": safe_error(exc)}))
                continue
            print(json.dumps({"endpoint": f"{module}?form={form}", "data": anonymize(data)}, ensure_ascii=False))
    except (OSError, RuntimeError, ValueError, urllib.error.URLError) as exc:
        print(f"diagnostic failed: {safe_error(exc)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

