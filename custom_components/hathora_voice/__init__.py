"""The Hathora Voice integration."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import HathoraAPIClient
from .const import (
    DOMAIN,
    CONF_API_TOKEN,
    CONF_TTS_BASE_URL,
    CONF_STT_BASE_URL,
    DEFAULT_TTS_BASE_URL,
    DEFAULT_STT_BASE_URL,
)

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.TTS, Platform.STT]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Hathora Voice from a config entry."""
    _LOGGER.debug("Setting up Hathora Voice integration")

    # Get the aiohttp session
    session = async_get_clientsession(hass)

    # Create the API client
    client = HathoraAPIClient(
        api_token=entry.data[CONF_API_TOKEN],
        tts_base_url=entry.data.get(CONF_TTS_BASE_URL, DEFAULT_TTS_BASE_URL),
        stt_base_url=entry.data.get(CONF_STT_BASE_URL, DEFAULT_STT_BASE_URL),
        session=session,
    )

    # Store the client in hass.data
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = {
        "client": client,
    }

    # Set up platforms
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Register update listener for options changes
    entry.async_on_unload(entry.add_update_listener(async_update_options))

    _LOGGER.info("Hathora Voice integration setup complete")
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    _LOGGER.debug("Unloading Hathora Voice integration")

    # Unload platforms
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if unload_ok:
        # Clean up stored data
        hass.data[DOMAIN].pop(entry.entry_id, None)

        # Clean up domain data if empty
        if not hass.data[DOMAIN]:
            hass.data.pop(DOMAIN, None)

    return unload_ok


async def async_update_options(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Handle options update."""
    _LOGGER.debug("Hathora Voice options updated, reloading")
    await hass.config_entries.async_reload(entry.entry_id)
