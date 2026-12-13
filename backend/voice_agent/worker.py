"""
worker.py — LiveKit realtime voice advisory agent (separate process).

Audio pipeline (all open-source except the voice itself):
    user mic (browser) -> LiveKit room -> faster-whisper local STT
    -> AdvisoryLLM (multi-provider LLM + heuristic fallback)
    -> ElevenLabs TTS -> LiveKit room -> browser speakers

Run:
    pip install -r backend/requirements-voice.txt
    python -m backend.voice_agent.worker

Requirements (backend/.env):
    LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET, SARVAM_API_KEY (or ELEVENLABS_API_KEY)

Get free LiveKit creds at https://cloud.livekit.io (or self-host lk-server).
The browser joins the same LIVEKIT_ADVISOR_ROOM using the token minted by
POST /api/voice/livekit-token.

Targets livekit-agents==1.8.x (see backend/requirements-voice.txt).
"""
from __future__ import annotations

import asyncio
import logging
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("backend.voice_agent.worker")


async def run_voice_agent() -> None:
    # Optional dependencies are imported lazily so this package never breaks
    # the main FastAPI app when the voice stack is not installed.
    try:
        from livekit import api, rtc
        from livekit.agents import Agent, AgentSession
        from livekit.plugins import elevenlabs, silero
    except ImportError:
        raise SystemExit(
            "LiveKit dependencies are missing.\n"
            "Install them with:  pip install -r backend/requirements-voice.txt"
        )

    from backend.core.config import (
        LIVEKIT_ADVISOR_ROOM,
        LIVEKIT_API_KEY,
        LIVEKIT_API_SECRET,
        LIVEKIT_URL,
    )
    from backend.voice_agent.llm import SYSTEM_PROMPT, AdvisoryLLM
    from backend.voice_agent.stt import FasterWhisperSTT

    if not (LIVEKIT_URL and LIVEKIT_API_KEY and LIVEKIT_API_SECRET):
        raise SystemExit(
            "LiveKit is not configured. Add LIVEKIT_URL, LIVEKIT_API_KEY and "
            "LIVEKIT_API_SECRET to backend/.env (see backend/.env.example)."
        )

    import os

    elevenlabs_key = os.getenv("ELEVENLABS_API_KEY", "")
    sarvam_key = os.getenv("SARVAM_API_KEY", "").strip()
    if sarvam_key:
        try:
            from livekit.plugins import sarvam
        except ImportError:
            raise SystemExit("Install the Sarvam LiveKit plugin from requirements-voice.txt.")
        voice_language = os.getenv("SARVAM_VOICE_LANGUAGE", "hi-IN")
        stt_engine = sarvam.STT(language=voice_language, model="saaras:v3", mode="codemix")
        tts_engine = sarvam.TTS(target_language_code=voice_language, model="bulbul:v3", speaker="shubh")
    elif elevenlabs_key:
        stt_engine = FasterWhisperSTT()
        tts_engine = elevenlabs.TTS(api_key=elevenlabs_key)
    else:
        raise SystemExit("Configure SARVAM_API_KEY or ELEVENLABS_API_KEY for realtime voice.")

    agent_token = (
        api.AccessToken(LIVEKIT_API_KEY, LIVEKIT_API_SECRET)
        .with_identity("advisor-agent")
        .with_name("Business Saathi")
        .with_grants(
            api.VideoGrants(
                room_join=True,
                room=LIVEKIT_ADVISOR_ROOM,
                can_publish=True,
                can_subscribe=True,
            )
        )
    )

    logger.info("Connecting to LiveKit room '%s' at %s", LIVEKIT_ADVISOR_ROOM, LIVEKIT_URL)
    room = rtc.Room()
    await room.connect(LIVEKIT_URL, agent_token.to_jwt())

    session = AgentSession(
        vad=silero.VAD.load(),
        stt=stt_engine,
        llm=AdvisoryLLM(),
        # The plugin reads ELEVEN_API_KEY; our project key is ELEVENLABS_API_KEY.
        tts=tts_engine,
    )
    agent = Agent(
        instructions=SYSTEM_PROMPT,
        allow_interruptions=True,
        min_endpointing_delay=0.5,
    )
    await session.start(agent=agent, room=room)

    logger.info("Voice agent running. Speak from the browser panel. Ctrl+C to stop.")
    session_closed = False
    try:
        while True:
            await asyncio.sleep(1)
    except (asyncio.CancelledError, KeyboardInterrupt):
        pass
    finally:
        if not session_closed:
            try:
                await session.aclose()
            except Exception as e:
                logger.warning(f"Error closing voice session: {e}")
        await room.disconnect()
        logger.info("Voice agent stopped.")


def main() -> None:
    try:
        asyncio.run(run_voice_agent())
    except KeyboardInterrupt:
        print("\nVoice agent stopped by user.")
        sys.exit(0)
    except SystemExit as e:
        print(f"{e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
