"""Hathora Speech-to-Text platform."""

from __future__ import annotations

from collections.abc import AsyncIterable
import io
import logging
import wave

from homeassistant.components.stt import (
    AudioBitRates,
    AudioChannels,
    AudioCodecs,
    AudioFormats,
    AudioSampleRates,
    SpeechMetadata,
    SpeechResult,
    SpeechResultState,
    SpeechToTextEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import HathoraAPIClient, HathoraAPIError
from .const import (
    DOMAIN,
    SUPPORTED_LANGUAGES,
    DEFAULT_LANGUAGE,
)

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Hathora STT from a config entry."""
    client: HathoraAPIClient = hass.data[DOMAIN][config_entry.entry_id]["client"]

    async_add_entities(
        [
            HathoraSTTEntity(
                hass,
                config_entry,
                client,
            )
        ]
    )


class HathoraSTTEntity(SpeechToTextEntity):
    """Hathora Speech-to-Text entity."""

    _attr_has_entity_name = True
    _attr_name = "Hathora STT"

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ConfigEntry,
        client: HathoraAPIClient,
    ) -> None:
        """Initialize the STT entity."""
        self.hass = hass
        self._config_entry = config_entry
        self._client = client
        self._attr_unique_id = f"{config_entry.entry_id}_stt"

    @property
    def supported_languages(self) -> list[str]:
        """Return a list of supported languages."""
        return SUPPORTED_LANGUAGES

    @property
    def supported_formats(self) -> list[AudioFormats]:
        """Return a list of supported formats."""
        return [AudioFormats.WAV, AudioFormats.OGG]

    @property
    def supported_codecs(self) -> list[AudioCodecs]:
        """Return a list of supported codecs."""
        return [AudioCodecs.PCM, AudioCodecs.OPUS]

    @property
    def supported_bit_rates(self) -> list[AudioBitRates]:
        """Return a list of supported bit rates."""
        return [AudioBitRates.BITRATE_16]

    @property
    def supported_sample_rates(self) -> list[AudioSampleRates]:
        """Return a list of supported sample rates."""
        return [
            AudioSampleRates.SAMPLERATE_16000,
            AudioSampleRates.SAMPLERATE_44100,
            AudioSampleRates.SAMPLERATE_48000,
        ]

    @property
    def supported_channels(self) -> list[AudioChannels]:
        """Return a list of supported channels."""
        return [AudioChannels.CHANNEL_MONO, AudioChannels.CHANNEL_STEREO]

    async def async_process_audio_stream(
        self,
        metadata: SpeechMetadata,
        stream: AsyncIterable[bytes],
    ) -> SpeechResult:
        """Process an audio stream to text.

        Args:
            metadata: Audio metadata.
            stream: Async iterator of audio chunks.

        Returns:
            SpeechResult with transcribed text.
        """
        _LOGGER.debug(
            "STT request: language=%s, format=%s, codec=%s, sample_rate=%s",
            metadata.language,
            metadata.format,
            metadata.codec,
            metadata.sample_rate,
        )

        # Collect all audio chunks
        audio_chunks: list[bytes] = []
        async for chunk in stream:
            audio_chunks.append(chunk)

        if not audio_chunks:
            _LOGGER.warning("No audio data received")
            return SpeechResult(text="", result=SpeechResultState.ERROR)

        audio_data = b"".join(audio_chunks)
        _LOGGER.debug("Collected %d bytes of audio data", len(audio_data))

        # Determine content type and filename based on format
        if metadata.format == AudioFormats.WAV:
            content_type = "audio/wav"
            filename = "audio.wav"
            # Ensure proper WAV header if needed
            audio_data = self._ensure_wav_header(audio_data, metadata)
        elif metadata.format == AudioFormats.OGG:
            content_type = "audio/ogg"
            filename = "audio.ogg"
        else:
            content_type = "audio/webm"
            filename = "audio.webm"

        try:
            text = await self._client.async_stt(
                audio_data=audio_data,
                filename=filename,
                content_type=content_type,
            )

            if text:
                _LOGGER.debug("STT result: %s", text)
                return SpeechResult(text=text, result=SpeechResultState.SUCCESS)
            else:
                _LOGGER.warning("STT returned empty text")
                return SpeechResult(text="", result=SpeechResultState.ERROR)

        except HathoraAPIError as err:
            _LOGGER.error("STT failed: %s", err)
            return SpeechResult(text="", result=SpeechResultState.ERROR)

    def _ensure_wav_header(
        self,
        audio_data: bytes,
        metadata: SpeechMetadata,
    ) -> bytes:
        """Ensure audio data has proper WAV header.

        Args:
            audio_data: Raw audio data.
            metadata: Audio metadata.

        Returns:
            Audio data with proper WAV header.
        """
        # Check if data already has WAV header (starts with RIFF)
        if audio_data[:4] == b"RIFF":
            return audio_data

        # Create WAV header for raw PCM data
        sample_rate = int(metadata.sample_rate)
        channels = 1 if metadata.channels == AudioChannels.CHANNEL_MONO else 2
        bits_per_sample = 16  # Assuming 16-bit audio

        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav_file:
            wav_file.setnchannels(channels)
            wav_file.setsampwidth(bits_per_sample // 8)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(audio_data)

        return buffer.getvalue()
