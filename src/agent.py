#!/usr/bin/env python3
"""
Al-Muhami Voice AI Agent - Main Entry Point.

This module provides the CLI interface and worker setup for the LiveKit agent.
Supports commands:
  - start: Connect to LiveKit and start accepting jobs
  - download-files: Pre-download required model files
"""

import logging
import os

from dotenv import load_dotenv
from livekit import agents
from livekit.agents import AgentServer, JobContext, cli

from .agents import IntakeAssistant
from .config import get_settings
from .config.prompt_loader import get_initial_greeting
from .session import create_agent_session

# Load environment variables from .env file
load_dotenv()

logger = logging.getLogger(__name__)

# Initialize the LiveKit agent server
server = AgentServer()


@server.rtc_session()
async def entrypoint(ctx: JobContext) -> None:
    """
    Main entry point for the LiveKit agent worker.

    This function is called when a new room/job is assigned to the agent.

    Args:
        ctx: Job context from LiveKit
    """
    # Get settings (should be fast - cached)
    settings = get_settings()

    # Load provider configuration
    from .config.providers import load_providers_config

    providers_config = load_providers_config()

    # Create agent session using provider factories
    from livekit.agents import AgentSession
    from livekit.plugins import silero
    from livekit.plugins.turn_detector.multilingual import MultilingualModel

    from .providers import create_llm, create_stt, create_tts

    session = AgentSession(
        # Create providers from config.yaml
        stt=create_stt(providers_config.stt.primary, settings),
        llm=create_llm(providers_config.llm.primary, settings),
        tts=create_tts(providers_config.tts.primary, settings),
        # VAD: Silero (no config needed)
        vad=silero.VAD.load(),
        # Turn detection
        turn_detection=MultilingualModel(),
    )

    # Create session logger with unique session ID
    from .utils.session_logger import SessionLogger
    session_logger = SessionLogger(room_name=ctx.room.name)

    # Create the intake assistant
    assistant = IntakeAssistant(settings, session_logger=session_logger)

    # Start the session - this accepts the job
    await session.start(
        room=ctx.room,
        agent=assistant,
    )

    logger.info(f"Agent session started for room: {ctx.room.name}")
    session_logger.log_info(f"Agent session started for room: {ctx.room.name}")

    # Generate the initial greeting in English (before language detection)
    initial_greeting = get_initial_greeting("en")
    await session.say(initial_greeting)


def main() -> None:
    """
    Main CLI entry point.

    Handles:
      - start: Starts the agent worker
      - download-files: Downloads required models
    """
    try:
        # Load and validate configuration
        logger.info("Loading configuration...")
        settings = get_settings()

        logger.info("Validating API keys...")
        settings.validate_api_keys()

        # Load provider configuration
        from .config.providers import load_providers_config

        logger.info("Loading provider configuration...")
        providers_config = load_providers_config()

        # Validate all providers are installed
        from .providers import validate_provider_installed

        logger.info("Validating providers...")
        validate_provider_installed(providers_config.llm.primary.name, "llm")
        validate_provider_installed(providers_config.stt.primary.name, "stt")
        validate_provider_installed(providers_config.tts.primary.name, "tts")

        # Validate fallback providers if configured
        if providers_config.llm.fallback:
            validate_provider_installed(providers_config.llm.fallback.name, "llm")
        if providers_config.stt.fallback:
            validate_provider_installed(providers_config.stt.fallback.name, "stt")
        if providers_config.tts.fallback:
            validate_provider_installed(providers_config.tts.fallback.name, "tts")

        logger.info("✅ Configuration loaded successfully")
        logger.info(f"Agent Name: {settings.agent_name}")
        logger.info(f"Default Language: {settings.default_language}")
        logger.info(f"Environment: {settings.environment}")
        logger.info(f"LiveKit URL: {settings.livekit_url}")
        logger.info("")
        logger.info("Provider Configuration:")
        logger.info(
            f"  LLM: {providers_config.llm.primary.name} ({providers_config.llm.primary.model})"
        )
        logger.info(
            f"  STT: {providers_config.stt.primary.name} ({providers_config.stt.primary.model})"
        )
        logger.info(
            f"  TTS: {providers_config.tts.primary.name} ({providers_config.tts.primary.model})"
        )
        if providers_config.llm.fallback:
            logger.info(
                f"  LLM Fallback: {providers_config.llm.fallback.name} ({providers_config.llm.fallback.model})"
            )

        logger.info("")
        logger.info("🚀 Starting Al-Muhami Voice AI Agent...")
        logger.info("Press Ctrl+C to stop")

        # Run the agent server using LiveKit's CLI
        cli.run_app(server)

    except ImportError as e:
        logger.error(f"❌ Provider not installed: {e}")
        exit(1)
    except ValueError as e:
        logger.error(f"❌ Configuration error: {e}")
        exit(1)
    except Exception as e:
        logger.error(f"❌ Unexpected error: {e}", exc_info=True)
        exit(1)


if __name__ == "__main__":
    main()
