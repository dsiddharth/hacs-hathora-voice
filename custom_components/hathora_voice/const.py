"""Constants for the Hathora Voice integration."""

DOMAIN = "hathora_voice"

# API Endpoints
DEFAULT_TTS_BASE_URL = "https://model-marketplace-api-dev.fly.dev"
DEFAULT_STT_BASE_URL = "https://app-1c7bebb9-6977-4101-9619-833b251b86d1.app.hathora.dev"

TTS_ENDPOINT = "/inference/v1/tts"
STT_ENDPOINT = "/v1/transcribe"

# TTS Configuration
DEFAULT_TTS_MODEL = "hexgrad-kokoro-82m"
DEFAULT_TTS_VOICE = "af_bella"
DEFAULT_TTS_SPEED = 1.0

# Available TTS Models
TTS_MODELS = [
    "hexgrad-kokoro-82m",
]

# Available TTS Voices
TTS_VOICES = [
    "af_bella",
    "af_nicole",
    "af_sarah",
    "af_sky",
    "am_adam",
    "am_michael",
    "bf_emma",
    "bf_isabella",
    "bm_george",
    "bm_lewis",
]

# Supported Languages
SUPPORTED_LANGUAGES = ["en"]
DEFAULT_LANGUAGE = "en"

# Audio Configuration
SUPPORTED_AUDIO_FORMATS = ["wav", "ogg", "webm"]
TTS_AUDIO_OUTPUT = "wav"

# Config Entry Keys
CONF_API_TOKEN = "api_token"
CONF_TTS_BASE_URL = "tts_base_url"
CONF_STT_BASE_URL = "stt_base_url"
CONF_TTS_MODEL = "tts_model"
CONF_TTS_VOICE = "tts_voice"
CONF_TTS_SPEED = "tts_speed"

# Platform types
PLATFORMS = ["tts", "stt"]
