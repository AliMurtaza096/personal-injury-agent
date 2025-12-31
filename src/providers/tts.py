"""
TTS (Text-to-Speech) provider factory.

Registry-based factory for creating TTS instances from configuration.
"""

import logging
from typing import Callable, Dict

from livekit.agents.tts import TTS

from ..config.settings import Settings
from .base import TTSProviderConfig
from .validation import validate_provider_installed

logger = logging.getLogger(__name__)

# Type alias for TTS factory functions
TTSFactory = Callable[[TTSProviderConfig, Settings], TTS]

# Registry mapping provider names to factory functions
TTS_REGISTRY: Dict[str, TTSFactory] = {}


def register_tts(name: str):
    """
    Decorator to register TTS factory functions.

    Usage:
        @register_tts("elevenlabs")
        def create_elevenlabs_tts(config, settings):
            ...
    """

    def decorator(func: TTSFactory) -> TTSFactory:
        TTS_REGISTRY[name] = func
        logger.debug(f"Registered TTS provider: {name}")
        return func

    return decorator


@register_tts("elevenlabs")
def create_elevenlabs_tts(config: TTSProviderConfig, settings: Settings) -> TTS:
    """Create ElevenLabs TTS instance."""
    from livekit.plugins import elevenlabs

    # Use voice from config if provided, otherwise fall back to settings
    voice_id = config.voice or settings.elevenlabs_voice_id

    return elevenlabs.TTS(
        api_key=settings.elevenlabs_api_key,
        voice_id=voice_id,
        model=config.model,
    )


@register_tts("cartesia")
def create_cartesia_tts(config: TTSProviderConfig, settings: Settings) -> TTS:
    """Create Cartesia TTS instance."""
    from livekit.plugins import cartesia

    if not settings.cartesia_api_key:
        raise ValueError(
            "CARTESIA_API_KEY not found in .env\n"
            "Add to your .env file:\n"
            "CARTESIA_API_KEY=your_api_key_here\n\n"
            "Get your API key from: https://cartesia.ai/"
        )

    # Cartesia uses voice embeddings
    voice = config.voice or "f786b574-daa5-4673-aa0c-cbe3e8534c02"  # Default voice

    return cartesia.TTS(
        api_key=settings.cartesia_api_key,
        model=config.model,
        voice=voice,
    )


@register_tts("openai")
def create_openai_tts(config: TTSProviderConfig, settings: Settings) -> TTS:
    """Create OpenAI TTS instance."""
    from livekit.plugins import openai

    # OpenAI TTS uses voice names like "alloy", "echo", "fable"
    voice = config.voice or "alloy"

    return openai.TTS(
        api_key=settings.openai_api_key,
        model=config.model,
        voice=voice,
    )


def create_tts(config: TTSProviderConfig, settings: Settings) -> TTS:
    """
    Create TTS instance from configuration.

    Args:
        config: TTS provider configuration from config.yaml
        settings: Application settings with API keys from .env

    Returns:
        Configured TTS instance

    Raises:
        ImportError: If provider package not installed
        ValueError: If provider unknown or configuration invalid
    """
    provider_name = config.name

    # Validate provider is installed
    validate_provider_installed(provider_name, "tts")

    # Get factory function from registry
    factory = TTS_REGISTRY.get(provider_name)
    if not factory:
        available = ", ".join(TTS_REGISTRY.keys())
        raise ValueError(
            f"Unknown TTS provider: {provider_name}\n"
            f"Available providers: {available}\n\n"
            f"To add support for '{provider_name}', register it in src/providers/tts.py"
        )

    # Create and return TTS instance
    logger.info(f"Creating TTS: {provider_name} (model: {config.model})")
    return factory(config, settings)
