"""Optional server-only Sarvam speech provider; no secrets in logs or responses."""
import base64
import logging
import os

import httpx
from backend.core.voice_languages import infer_language, LANGUAGE_NAMES

log = logging.getLogger(__name__)
BASE = "https://api.sarvam.ai"


def get_key() -> str:
    return os.getenv("SARVAM_API_KEY", "").strip()


def audio_file(data: bytes) -> tuple[str, bytes, str]:
    if data.startswith(b"RIFF") and data[8:12] == b"WAVE":
        return ("audio.wav", data, "audio/wav")
    if data.startswith(b"OggS"):
        return ("audio.ogg", data, "audio/ogg")
    if data[4:8] == b"ftyp":
        return ("audio.m4a", data, "audio/mp4")
    if data.startswith(b"ID3") or data[:2] == b"\xff\xfb":
        return ("audio.mp3", data, "audio/mpeg")
    return ("audio.webm", data, "audio/webm")


async def transcribe(data: bytes, key: str, language_code: str = "unknown") -> str:
    if not data or not key:
        return ""
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(20.0, connect=5.0)) as client:
            response = await client.post(
                BASE + "/speech-to-text",
                headers={"api-subscription-key": key},
                files={"file": audio_file(data)},
                data={"model": "saaras:v4", "mode": "codemix", "language_code": language_code if language_code in LANGUAGE_NAMES else "unknown"},
            )
        if response.status_code == 200:
            text = response.json().get("transcript")
            return text.strip() if isinstance(text, str) else ""
        log.warning("Sarvam STT failed (HTTP %s)", response.status_code)
    except Exception as error:
        log.warning("Sarvam STT failed (%s)", type(error).__name__)
    return ""


async def synthesize(text: str, key: str, language_code: str | None = None) -> bytes:
    if not text.strip() or not key:
        return b""
    language = language_code if language_code in LANGUAGE_NAMES else infer_language(text)
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(20.0, connect=5.0)) as client:
            response = await client.post(
                BASE + "/text-to-speech",
                headers={"api-subscription-key": key},
                json={"text": text.strip()[:2500], "language_code": language,
                      "model": "bulbul:v3", "speaker": "shubh", "output_audio_codec": "wav",
                      "speech_sample_rate": 22050, "enable_preprocessing": True},
            )
        if response.status_code == 200:
            audios = response.json().get("audios")
            if isinstance(audios, list) and len(audios) == 1 and isinstance(audios[0], str):
                decoded = base64.b64decode(audios[0], validate=True)
                if decoded.startswith(b"RIFF") and decoded[8:12] == b"WAVE" and len(decoded) > 44:
                    return decoded
            log.warning("Sarvam TTS returned invalid WAV audio")
        else:
            log.warning("Sarvam TTS failed (HTTP %s)", response.status_code)
    except Exception as error:
        log.warning("Sarvam TTS failed (%s)", type(error).__name__)
    return b""

async def translate_text(text: str, language_code: str, key: str) -> str:
    """Translate an existing English answer once, without additional LLM tokens."""
    if not key or language_code not in LANGUAGE_NAMES or not text.strip():
        return ""
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(15, connect=5)) as client:
            response = await client.post(BASE + "/translate", headers={"api-subscription-key": key}, json={
                "input": text[:2000], "source_language_code": "en-IN",
                "target_language_code": language_code, "model": "sarvam-translate:v1",
                "mode": "formal", "numerals_format": "international",
            })
        if response.status_code == 200:
            result = response.json().get("translated_text")
            if isinstance(result, str):
                return result.strip()
    except (httpx.HTTPError, ValueError, TypeError):
        pass
    return ""
