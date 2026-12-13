"""Offline contract tests: no real speech data, model downloads or API calls."""
import asyncio
import base64
import io
import unittest
import wave
from unittest.mock import patch

import httpx

from backend.core import sarvam_voice


def fake_wave() -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(16000)
        audio.writeframes(b"\x00\x00" * 100)
    return buf.getvalue()


class SarvamContractTests(unittest.TestCase):
    def run_mock(self, func, handler):
        real = httpx.AsyncClient
        with patch.object(sarvam_voice.httpx, "AsyncClient", side_effect=lambda **kw: real(transport=httpx.MockTransport(handler), **kw)):
            return asyncio.run(func)

    def test_transcript_request(self):
        def handler(req):
            self.assertEqual(req.url.path, "/speech-to-text")
            self.assertEqual(req.headers["api-subscription-key"], "dummy-test-key")
            self.assertIn(b"saaras:v4", req.content)
            self.assertIn(b"audio.wav", req.content)
            return httpx.Response(200, json={"transcript": "नमस्ते business"})
        self.assertEqual(self.run_mock(sarvam_voice.transcribe(fake_wave(), "dummy-test-key"), handler), "नमस्ते business")

    def test_tts_wav_and_language(self):
        import json
        sample = fake_wave()
        def handler(req):
            payload = json.loads(req.content)
            self.assertEqual(req.url.path, "/text-to-speech")
            self.assertEqual(payload["language_code"], "hi-IN")
            self.assertEqual(payload["output_audio_codec"], "wav")
            self.assertEqual(payload["model"], "bulbul:v3")
            return httpx.Response(200, json={"audios": [base64.b64encode(sample).decode()]})
        self.assertEqual(self.run_mock(sarvam_voice.synthesize("नमस्ते", "dummy-test-key"), handler), sample)

    def test_failure_and_invalid_audio(self):
        self.assertEqual(self.run_mock(sarvam_voice.transcribe(fake_wave(), "dummy"), lambda req: httpx.Response(401)), "")
        self.assertEqual(self.run_mock(sarvam_voice.synthesize("hello", "dummy"), lambda req: httpx.Response(200, json={"audios":["not valid"]})), b"")
        self.assertEqual(asyncio.run(sarvam_voice.synthesize("hello", "")), b"")

    def test_file_types(self):
        self.assertEqual(sarvam_voice.audio_file(b"0000ftyp")[2], "audio/mp4")
        self.assertEqual(sarvam_voice.audio_file(b"OggS")[2], "audio/ogg")
        self.assertEqual(sarvam_voice.audio_file(b"\x1a\x45\xdf\xa3")[2], "audio/webm")


if __name__ == "__main__":
    unittest.main()
