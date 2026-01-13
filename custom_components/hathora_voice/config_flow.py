"""Config flow for Hathora Voice integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.const import CONF_API_TOKEN
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import HathoraAPIClient, HathoraAPIError
from .const import (
    DOMAIN,
    CONF_TTS_BASE_URL,
    CONF_STT_BASE_URL,
    CONF_TTS_MODEL,
    CONF_TTS_VOICE,
    CONF_TTS_SPEED,
    DEFAULT_TTS_BASE_URL,
    DEFAULT_STT_BASE_URL,
    DEFAULT_TTS_MODEL,
    DEFAULT_TTS_VOICE,
    DEFAULT_TTS_SPEED,
    TTS_MODELS,
    TTS_VOICES,
)

_LOGGER = logging.getLogger(__name__)


class HathoraConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Hathora Voice."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the config flow."""
        self._data: dict[str, Any] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Get the options flow for this handler."""
        return HathoraOptionsFlow(config_entry)

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step - API credentials."""
        errors: dict[str, str] = {}

        if user_input is not None:
            # Validate the API token
            session = async_get_clientsession(self.hass)
            client = HathoraAPIClient(
                api_token=user_input[CONF_API_TOKEN],
                tts_base_url=user_input.get(CONF_TTS_BASE_URL, DEFAULT_TTS_BASE_URL),
                stt_base_url=user_input.get(CONF_STT_BASE_URL, DEFAULT_STT_BASE_URL),
                session=session,
            )

            try:
                await client.async_validate_credentials()
            except HathoraAPIError as err:
                _LOGGER.error("Failed to validate credentials: %s", err)
                if err.status_code == 401:
                    errors["base"] = "invalid_auth"
                else:
                    errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected error during validation")
                errors["base"] = "unknown"
            else:
                self._data = user_input
                return await self.async_step_tts_settings()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_API_TOKEN): str,
                    vol.Optional(
                        CONF_TTS_BASE_URL, default=DEFAULT_TTS_BASE_URL
                    ): str,
                    vol.Optional(
                        CONF_STT_BASE_URL, default=DEFAULT_STT_BASE_URL
                    ): str,
                }
            ),
            errors=errors,
        )

    async def async_step_tts_settings(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle TTS settings step."""
        if user_input is not None:
            self._data.update(user_input)
            return self.async_create_entry(
                title="Hathora Voice",
                data=self._data,
            )

        return self.async_show_form(
            step_id="tts_settings",
            data_schema=vol.Schema(
                {
                    vol.Optional(
                        CONF_TTS_MODEL, default=DEFAULT_TTS_MODEL
                    ): vol.In(TTS_MODELS),
                    vol.Optional(
                        CONF_TTS_VOICE, default=DEFAULT_TTS_VOICE
                    ): vol.In(TTS_VOICES),
                    vol.Optional(
                        CONF_TTS_SPEED, default=DEFAULT_TTS_SPEED
                    ): vol.All(
                        vol.Coerce(float), vol.Range(min=0.25, max=4.0)
                    ),
                }
            ),
        )


class HathoraOptionsFlow(OptionsFlow):
    """Handle options flow for Hathora Voice."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize options flow."""
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage the options."""
        if user_input is not None:
            # Merge with existing data
            new_data = {**self._config_entry.data, **user_input}
            self.hass.config_entries.async_update_entry(
                self._config_entry, data=new_data
            )
            return self.async_create_entry(title="", data={})

        current_data = self._config_entry.data

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional(
                        CONF_API_TOKEN,
                        default=current_data.get(CONF_API_TOKEN, ""),
                    ): str,
                    vol.Optional(
                        CONF_TTS_BASE_URL,
                        default=current_data.get(CONF_TTS_BASE_URL, DEFAULT_TTS_BASE_URL),
                    ): str,
                    vol.Optional(
                        CONF_STT_BASE_URL,
                        default=current_data.get(CONF_STT_BASE_URL, DEFAULT_STT_BASE_URL),
                    ): str,
                    vol.Optional(
                        CONF_TTS_MODEL,
                        default=current_data.get(CONF_TTS_MODEL, DEFAULT_TTS_MODEL),
                    ): vol.In(TTS_MODELS),
                    vol.Optional(
                        CONF_TTS_VOICE,
                        default=current_data.get(CONF_TTS_VOICE, DEFAULT_TTS_VOICE),
                    ): vol.In(TTS_VOICES),
                    vol.Optional(
                        CONF_TTS_SPEED,
                        default=current_data.get(CONF_TTS_SPEED, DEFAULT_TTS_SPEED),
                    ): vol.All(
                        vol.Coerce(float), vol.Range(min=0.25, max=4.0)
                    ),
                }
            ),
        )
