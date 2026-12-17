"""Config and options flows."""

from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PASSWORD
from homeassistant.core import callback

from .api import TPLinkExtenderApi, TPLinkExtenderAuthError, TPLinkExtenderError
from .const import (
    CONF_SCAN_INTERVAL,
    CONF_TRACK_CLIENTS,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_TRACK_CLIENTS,
    DOMAIN,
    MIN_SCAN_INTERVAL,
    NAME,
)


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            api = TPLinkExtenderApi(user_input[CONF_HOST], user_input[CONF_PASSWORD])
            try:
                data = await api.async_get_data()
                identity = data.get("identity")
                if not identity:
                    raise TPLinkExtenderError("Device identity was not returned")
                await self.async_set_unique_id(str(identity).lower().replace(":", "-").replace("-", ""))
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=NAME, data=user_input)
            except TPLinkExtenderAuthError:
                errors["base"] = "invalid_auth"
            except TPLinkExtenderError:
                errors["base"] = "cannot_connect"
            finally:
                await api.async_close()
        schema = vol.Schema({
            vol.Required(CONF_HOST): str,
            vol.Required(CONF_PASSWORD): str,
        })
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return OptionsFlowHandler()


class OptionsFlowHandler(config_entries.OptionsFlow):
    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({
                vol.Required(CONF_SCAN_INTERVAL, default=self.config_entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)): vol.All(int, vol.Range(min=MIN_SCAN_INTERVAL, max=3600)),
                vol.Required(CONF_TRACK_CLIENTS, default=self.config_entry.options.get(CONF_TRACK_CLIENTS, DEFAULT_TRACK_CLIENTS)): bool,
            }),
        )

