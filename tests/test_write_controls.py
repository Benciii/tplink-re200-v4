"""Mock-only tests for verified local write operations."""

import pytest

from custom_components.tplink_re200_v4.api import TPLinkExtenderApi


@pytest.mark.asyncio
async def test_controls_write_verified_payloads_and_read_back_state():
    api = TPLinkExtenderApi("192.0.2.10", "")
    responses = {
        ("admin/ledgeneral", "setting"): {"enable": "off"},
        ("admin/ledpm", "setting"): {"enable": "off", "time_start": "22:00", "time_end": "07:00"},
        ("admin/high_speed", "settings"): {"enable": "off", "mode": "auto", "manual_type": "5g"},
        ("admin/one_mesh", "mesh_info"): {"mesh_enable": "off", "ap_support_mesh": 1},
        ("admin/wireless", "wireless_2g"): {"enable": "off", "hwmode": "bgn"},
        ("admin/wireless", "wireless_5g"): {"enable": "on", "hwmode": "anac_5"},
    }
    writes = []

    async def read_one(module, form):
        return responses[(module, form)]

    async def write_one(module, form, values):
        writes.append((module, form, dict(values)))
        if module == "admin/ledgeneral":
            responses[(module, form)]["enable"] = values["enable"]
        elif module == "admin/ledpm":
            responses[(module, form)]["enable"] = values["enable"]
        elif module == "admin/high_speed":
            responses[(module, form)]["enable"] = values["enable"]
        elif module == "admin/one_mesh":
            responses[(module, form)]["mesh_enable"] = values["mesh_enable"]
        elif module == "admin/system":
            return {}
        else:
            band = "2g" if values["wireless_2g_enable"] == "on" else "5g"
            responses[("admin/wireless", f"wireless_{band}")]["enable"] = "on"
        return {}

    api._read_one = read_one
    api._write_one = write_one

    assert await api.async_set_led(True) is True
    assert await api.async_set_led_schedule(True) is True
    assert await api.async_set_high_speed(True) is True
    assert await api.async_set_onemesh(True) is True
    assert await api.async_set_wifi_band("2g", True) is True
    await api.async_reboot()

    assert writes[0] == ("admin/ledgeneral", "setting", {"enable": "on"})
    assert any(module == "admin/system" and form == "reboot" for module, form, _values in writes)


@pytest.mark.asyncio
async def test_control_rejects_unconfirmed_state():
    api = TPLinkExtenderApi("192.0.2.10", "")

    async def read_one(_module, _form):
        return {"enable": "off"}

    async def write_one(_module, _form, _values):
        return {}

    api._read_one = read_one
    api._write_one = write_one
    assert await api.async_set_led(False) is True

    async def mismatched_read(_module, _form):
        return {"enable": "off"}

    api._read_one = mismatched_read
    assert await api.async_set_led(True) is False
