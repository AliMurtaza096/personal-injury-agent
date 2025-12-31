"""
AgentSession factory for Al-Muhami Voice AI.

Creates and configures the AgentSession with STT, LLM, TTS, VAD, and turn detection.
"""

import logging

from livekit.agents import AgentSession
from livekit.plugins import deepgram, elevenlabs, openai, silero
from livekit.plugins.turn_detector.multilingual import MultilingualModel

from ..config.settings import Settings

logger = logging.getLogger(__name__)


def create_agent_session(settings: Settings) -> AgentSession:
    """
    Create and configure the voice AI agent session.

    Args:
        settings: Application settings with API keys

    Returns:
        Configured AgentSession instance
    """
    # Configure the agent session with STT, LLM, and TTS
    session = AgentSession(
        # Speech-to-Text: Deepgram Nova-2 streaming model
        stt=deepgram.STT(
            api_key=settings.deepgram_api_key,
            model="nova-2-general",
            language="multi",  # Multilingual support
            smart_format=True,
            punctuate=True,
        ),
        # Large Language Model: OpenAI GPT-4o
        llm=openai.LLM(
            api_key=settings.openai_api_key,
            model=settings.openai_model,
        ),
        # Text-to-Speech: ElevenLabs
        tts=elevenlabs.TTS(
            api_key=settings.elevenlabs_api_key,
            voice_id=settings.elevenlabs_voice_id,
            model="eleven_turbo_v2_5",  # Low-latency model
        ),
        # Voice Activity Detection: Silero VAD
        vad=silero.VAD.load(),
        # Turn detection for natural conversation flow
        turn_detection=MultilingualModel(),
    )

    logger.info("Agent session configured successfully")
    logger.info(f"- STT: Deepgram Nova-2 (multilingual)")
    logger.info(f"- LLM: {settings.openai_model}")
    logger.info(f"- TTS: ElevenLabs (voice: {settings.elevenlabs_voice_id})")

    return session
