"""Hathora Text-to-Speech platform."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.tts import (
    TextToSpeechEntity,
    TtsAudioType,
    Voice,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import HathoraAPIClient, HathoraAPIError
from .const import (
    DOMAIN,
    CONF_API_TOKEN,
    CONF_TTS_BASE_URL,
    CONF_TTS_MODEL,
    CONF_TTS_VOICE,
    CONF_TTS_SPEED,
    DEFAULT_TTS_BASE_URL,
    DEFAULT_TTS_MODEL,
    DEFAULT_TTS_VOICE,
    DEFAULT_TTS_SPEED,
    SUPPORTED_LANGUAGES,
    DEFAULT_LANGUAGE,
    TTS_VOICES,
)

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Hathora TTS from a config entry."""
    client: HathoraAPIClient = hass.data[DOMAIN][config_entry.entry_id]["client"]

    async_add_entities(
        [
            HathoraTTSEntity(
                hass,
                config_entry,
                client,
            )
        ]
    )


class HathoraTTSEntity(TextToSpeechEntity):
    """Hathora Text-to-Speech entity."""

    _attr_has_entity_name = True
    _attr_name = "Hathora TTS"

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ConfigEntry,
        client: HathoraAPIClient,
    ) -> None:
        """Initialize the TTS entity."""
        self.hass = hass
        self._config_entry = config_entry
        self._client = client
        self._attr_unique_id = f"{config_entry.entry_id}_tts"

        # Get configuration
        self._model = config_entry.data.get(CONF_TTS_MODEL, DEFAULT_TTS_MODEL)
        self._voice = config_entry.data.get(CONF_TTS_VOICE, DEFAULT_TTS_VOICE)
        self._speed = config_entry.data.get(CONF_TTS_SPEED, DEFAULT_TTS_SPEED)

    @property
    def supported_languages(self) -> list[str]:
        """Return a list of supported languages."""
        return SUPPORTED_LANGUAGES

    @property
    def default_language(self) -> str:
        """Return the default language."""
        return DEFAULT_LANGUAGE

    @property
    def supported_options(self) -> list[str]:
        """Return a list of supported options."""
        return ["voice", "speed"]

    @property
    def default_options(self) -> dict[str, Any]:
        """Return a dict including default options."""
        return {
            "voice": self._voice,
            "speed": self._speed,
        }

    def async_get_supported_voices(self, language: str) -> list[Voice] | None:
        """Return a list of supported voices for a language."""
        if language not in SUPPORTED_LANGUAGES:
            return None
        return [Voice(voice_id=v, name=v) for v in TTS_VOICES]

    async def async_get_tts_audio(
        self,
        message: str,
        language: str,
        options: dict[str, Any],
    ) -> TtsAudioType:
        """Convert text to speech using Hathora API.

        Args:
            message: Text to convert to speech.
            language: Language code.
            options: Additional options (voice, speed).

        Returns:
            Tuple of (audio_type, audio_data).
        """
        voice = options.get("voice", self._voice)
        speed = options.get("speed", self._speed)

        _LOGGER.debug(
            "TTS request: message=%s, language=%s, voice=%s, speed=%s",
            message[:50] + "..." if len(message) > 50 else message,
            language,
            voice,
            speed,
        )

        try:
            audio_data = await self._client.async_tts(
                text=message,
                model=self._model,
                voice=voice,
                speed=float(speed),
            )
            return ("wav", audio_data)

        except HathoraAPIError as err:
            _LOGGER.error("TTS failed: %s", err)
            return (None, None)
