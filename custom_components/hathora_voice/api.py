"""Hathora API client for TTS and STT services."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import aiohttp

from .const import (
    DEFAULT_TTS_BASE_URL,
    DEFAULT_STT_BASE_URL,
    TTS_ENDPOINT,
    STT_ENDPOINT,
    DEFAULT_TTS_MODEL,
    DEFAULT_TTS_VOICE,
    DEFAULT_TTS_SPEED,
)

_LOGGER = logging.getLogger(__name__)


class HathoraAPIError(Exception):
    """Exception for Hathora API errors."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        """Initialize the exception."""
        super().__init__(message)
        self.status_code = status_code


class HathoraAPIClient:
    """Client for interacting with Hathora Voice APIs."""

    def __init__(
        self,
        api_token: str,
        tts_base_url: str = DEFAULT_TTS_BASE_URL,
        stt_base_url: str = DEFAULT_STT_BASE_URL,
        session: aiohttp.ClientSession | None = None,
    ) -> None:
        """Initialize the API client.

        Args:
            api_token: Bearer token for API authentication.
            tts_base_url: Base URL for TTS API.
            stt_base_url: Base URL for STT API.
            session: Optional aiohttp session to reuse.
        """
        self._api_token = api_token
        self._tts_base_url = tts_base_url.rstrip("/")
        self._stt_base_url = stt_base_url.rstrip("/")
        self._session = session
        self._owns_session = session is None

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create an aiohttp session."""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
            self._owns_session = True
        return self._session

    async def close(self) -> None:
        """Close the API client session."""
        if self._owns_session and self._session and not self._session.closed:
            await self._session.close()

    async def async_tts(
        self,
        text: str,
        model: str = DEFAULT_TTS_MODEL,
        voice: str = DEFAULT_TTS_VOICE,
        speed: float = DEFAULT_TTS_SPEED,
    ) -> bytes:
        """Convert text to speech using Hathora TTS API.

        Args:
            text: Text to convert to speech.
            model: TTS model to use.
            voice: Voice to use for speech synthesis.
            speed: Speech speed multiplier.

        Returns:
            Audio data as bytes (WAV format).

        Raises:
            HathoraAPIError: If the API request fails.
        """
        session = await self._get_session()
        url = f"{self._tts_base_url}{TTS_ENDPOINT}"

        headers = {
            "Authorization": f"Bearer {self._api_token}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": model,
            "text": text,
            "voice": voice,
            "speed": speed,
        }

        _LOGGER.debug("TTS request to %s with voice=%s, model=%s", url, voice, model)

        try:
            async with session.post(
                url, json=payload, headers=headers, timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    _LOGGER.error(
                        "TTS API error: status=%s, response=%s", response.status, error_text
                    )
                    raise HathoraAPIError(
                        f"TTS API returned status {response.status}: {error_text}",
                        status_code=response.status,
                    )

                audio_data = await response.read()
                _LOGGER.debug("TTS response received: %d bytes", len(audio_data))
                return audio_data

        except aiohttp.ClientError as err:
            _LOGGER.error("TTS API connection error: %s", err)
            raise HathoraAPIError(f"Failed to connect to TTS API: {err}") from err
        except asyncio.TimeoutError as err:
            _LOGGER.error("TTS API timeout")
            raise HathoraAPIError("TTS API request timed out") from err

    async def async_stt(
        self,
        audio_data: bytes,
        filename: str = "audio.wav",
        content_type: str = "audio/wav",
    ) -> str:
        """Convert speech to text using Hathora STT API.

        Args:
            audio_data: Audio data as bytes.
            filename: Filename for the audio file in the form data.
            content_type: MIME type of the audio data.

        Returns:
            Transcribed text.

        Raises:
            HathoraAPIError: If the API request fails.
        """
        session = await self._get_session()
        url = f"{self._stt_base_url}{STT_ENDPOINT}"

        # Create multipart form data
        form_data = aiohttp.FormData()
        form_data.add_field(
            "file",
            audio_data,
            filename=filename,
            content_type=content_type,
        )

        _LOGGER.debug("STT request to %s with %d bytes of audio", url, len(audio_data))

        try:
            async with session.post(
                url, data=form_data, timeout=aiohttp.ClientTimeout(total=60)
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    _LOGGER.error(
                        "STT API error: status=%s, response=%s", response.status, error_text
                    )
                    raise HathoraAPIError(
                        f"STT API returned status {response.status}: {error_text}",
                        status_code=response.status,
                    )

                result = await response.json()
                text = result.get("text", "")
                _LOGGER.debug("STT response received: %s", text)
                return text

        except aiohttp.ClientError as err:
            _LOGGER.error("STT API connection error: %s", err)
            raise HathoraAPIError(f"Failed to connect to STT API: {err}") from err
        except asyncio.TimeoutError as err:
            _LOGGER.error("STT API timeout")
            raise HathoraAPIError("STT API request timed out") from err

    async def async_validate_credentials(self) -> bool:
        """Validate API credentials by making a test TTS request.

        Returns:
            True if credentials are valid.

        Raises:
            HathoraAPIError: If validation fails.
        """
        try:
            # Make a minimal TTS request to validate credentials
            await self.async_tts("test", speed=2.0)
            return True
        except HathoraAPIError as err:
            if err.status_code == 401:
                raise HathoraAPIError("Invalid API token") from err
            raise
