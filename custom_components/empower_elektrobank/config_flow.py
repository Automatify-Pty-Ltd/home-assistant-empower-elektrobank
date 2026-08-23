"""Config flow for Empower ElektroBank."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import (
    ElektrobankApi,
    ElektrobankAuthenticationError,
    ElektrobankConnectionError,
    normalize_host,
)
from .const import DEFAULT_HOST, DEFAULT_NAME, DEFAULT_USERNAME, DOMAIN
from .discovery import ElektrobankDiscoveryError, async_discover_hosts

CONF_AUTO_DISCOVER = "auto_discover"


class ElektrobankConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle an ElektroBank config flow."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Configure the local ElektroBank connection."""
        errors: dict[str, str] = {}

        if user_input is not None:
            try:
                host = normalize_host(user_input[CONF_HOST])
                api = ElektrobankApi(
                    async_get_clientsession(self.hass),
                    host,
                    user_input[CONF_USERNAME],
                    user_input[CONF_PASSWORD],
                )
                await api.async_get_data()
            except ElektrobankAuthenticationError:
                errors["base"] = "invalid_auth"
            except ElektrobankConnectionError:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(host)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=DEFAULT_NAME,
                    data={
                        CONF_HOST: host,
                        CONF_USERNAME: user_input[CONF_USERNAME],
                        CONF_PASSWORD: user_input[CONF_PASSWORD],
                    },
                )

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_HOST,
                    default=(user_input or {}).get(CONF_HOST, DEFAULT_HOST),
                ): str,
                vol.Required(
                    CONF_USERNAME,
                    default=(user_input or {}).get(CONF_USERNAME, DEFAULT_USERNAME),
                ): str,
                vol.Required(CONF_PASSWORD): str,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_reconfigure(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> FlowResult:
        """Update the local ElektroBank address or credentials."""
        errors: dict[str, str] = {}
        entry = self._get_reconfigure_entry()

        if user_input is not None:
            auto_discover = bool(user_input.get(CONF_AUTO_DISCOVER))
            try:
                host = (
                    entry.data[CONF_HOST]
                    if auto_discover
                    else normalize_host(user_input[CONF_HOST])
                )
            except ElektrobankConnectionError:
                host = entry.data[CONF_HOST]
                errors["base"] = "cannot_connect"

            entered_username = user_input.get(CONF_USERNAME, "").strip()
            username = entered_username or entry.data[CONF_USERNAME]
            entered_password = user_input.get(CONF_PASSWORD, "").strip()
            password = entered_password or entry.data[CONF_PASSWORD]
            session = async_get_clientsession(self.hass)

            if auto_discover and not errors:
                try:
                    discovered_hosts = await async_discover_hosts(
                        session, entry.data[CONF_HOST]
                    )
                except ElektrobankDiscoveryError:
                    errors["base"] = "discovery_unsupported"
                else:
                    if not discovered_hosts:
                        errors["base"] = "discovery_not_found"
                    elif len(discovered_hosts) > 1:
                        errors["base"] = "discovery_multiple"
                    else:
                        host = discovered_hosts[0]

            if not errors:
                api = ElektrobankApi(session, host, username, password)
                try:
                    await api.async_get_data()
                except ElektrobankAuthenticationError:
                    errors["base"] = "invalid_auth"
                except ElektrobankConnectionError:
                    errors["base"] = "cannot_connect"
                else:
                    return self.async_update_reload_and_abort(
                        entry,
                        data_updates={
                            CONF_HOST: host,
                            CONF_USERNAME: username,
                            CONF_PASSWORD: password,
                        },
                        description_placeholders={"host": host},
                    )

        current = user_input or entry.data
        schema = vol.Schema(
            {
                vol.Required(CONF_HOST, default=current[CONF_HOST]): str,
                vol.Optional(CONF_USERNAME, default=""): selector.TextSelector(
                    selector.TextSelectorConfig(autocomplete="off")
                ),
                vol.Optional(CONF_PASSWORD, default=""): selector.TextSelector(
                    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
                ),
                vol.Optional(CONF_AUTO_DISCOVER, default=False): bool,
            }
        )
        return self.async_show_form(
            step_id="reconfigure", data_schema=schema, errors=errors
        )
