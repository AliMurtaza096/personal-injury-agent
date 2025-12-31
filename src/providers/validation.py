"""
Provider validation utilities.

Validates that required provider packages are installed before use.
"""

import importlib
import logging

logger = logging.getLogger(__name__)

# Map of provider names to their package names
PROVIDER_PACKAGES = {
    # LLM providers
    "openai": "livekit.plugins.openai",
    "groq": "livekit.plugins.groq",
    "anthropic": "livekit.plugins.anthropic",
    "together": "livekit.plugins.together",
    # STT providers
    "deepgram": "livekit.plugins.deepgram",
    "assemblyai": "livekit.plugins.assemblyai",
    # TTS providers
    "elevenlabs": "livekit.plugins.elevenlabs",
    "cartesia": "livekit.plugins.cartesia",
}


def validate_provider_installed(provider_name: str, provider_type: str) -> None:
    """
    Validate that a provider package is installed.

    Args:
        provider_name: Name of the provider (e.g., "groq", "deepgram")
        provider_type: Type of provider ("llm", "stt", "tts")

    Raises:
        ImportError: If provider package is not installed, with helpful
                    installation instructions
    """
    package_name = PROVIDER_PACKAGES.get(provider_name)

    if not package_name:
        logger.warning(f"No package mapping found for provider: {provider_name}")
        return

    try:
        importlib.import_module(package_name)
        logger.debug(f"Provider '{provider_name}' is installed")
    except ImportError:
        raise ImportError(
            f"\n{'=' * 60}\n"
            f"❌ Provider '{provider_name}' selected for {provider_type.upper()} "
            f"but is not installed.\n\n"
            f"Install with:\n"
            f"  uv add 'livekit-agents[{provider_name}]'\n\n"
            f"Or install all common providers:\n"
            f"  uv add 'livekit-agents[groq,assemblyai,cartesia]'\n"
            f"{'=' * 60}\n"
        )
