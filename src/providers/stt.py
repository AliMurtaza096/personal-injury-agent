"""
STT (Speech-to-Text) provider factory.

Registry-based factory for creating STT instances from configuration.
"""

import logging
from typing import Callable, Dict

from livekit.agents.stt import STT

from ..config.settings import Settings
from .base import STTProviderConfig
from .validation import validate_provider_installed

logger = logging.getLogger(__name__)

# Type alias for STT factory functions
STTFactory = Callable[[STTProviderConfig, Settings], STT]

# Registry mapping provider names to factory functions
STT_REGISTRY: Dict[str, STTFactory] = {}


def register_stt(name: str):
    """
    Decorator to register STT factory functions.

    Usage:
        @register_stt("deepgram")
        def create_deepgram_stt(config, settings):
            ...
    """

    def decorator(func: STTFactory) -> STTFactory:
        STT_REGISTRY[name] = func
        logger.debug(f"Registered STT provider: {name}")
        return func

    return decorator


@register_stt("deepgram")
def create_deepgram_stt(config: STTProviderConfig, settings: Settings) -> STT:
    """Create Deepgram STT instance."""
    from livekit.plugins import deepgram

    return deepgram.STT(
        api_key=settings.deepgram_api_key,
        model=config.model,
        language=config.language,
        smart_format=config.smart_format,
        punctuate=config.punctuate,
    )


@register_stt("assemblyai")
def create_assemblyai_stt(config: STTProviderConfig, settings: Settings) -> STT:
    """Create AssemblyAI STT instance."""
    from livekit.plugins import assemblyai

    if not settings.assemblyai_api_key:
        raise ValueError(
            "ASSEMBLYAI_API_KEY not found in .env\n"
            "Add to your .env file:\n"
            "ASSEMBLYAI_API_KEY=your_api_key_here\n\n"
            "Get your API key from: https://www.assemblyai.com/dashboard/signup"
        )

    return assemblyai.STT(
        api_key=settings.assemblyai_api_key,
        model=config.model,
        language=config.language,
    )


@register_stt("groq")
def create_groq_stt(config: STTProviderConfig, settings: Settings) -> STT:
    """Create Groq STT instance (Whisper models)."""
    from livekit.plugins import groq

    if not settings.groq_api_key:
        raise ValueError(
            "GROQ_API_KEY not found in .env\n"
            "Add to your .env file:\n"
            "GROQ_API_KEY=your_api_key_here\n\n"
            "Get your API key from: https://console.groq.com/keys"
        )

    return groq.STT(
        api_key=settings.groq_api_key,
        model=config.model,
        detect_language=True,  # Enable automatic language detection
    )


def create_stt(config: STTProviderConfig, settings: Settings) -> STT:
    """
    Create STT instance from configuration.

    Args:
        config: STT provider configuration from config.yaml
        settings: Application settings with API keys from .env

    Returns:
        Configured STT instance

    Raises:
        ImportError: If provider package not installed
        ValueError: If provider unknown or configuration invalid
    """
    provider_name = config.name

    # Validate provider is installed
    validate_provider_installed(provider_name, "stt")

    # Get factory function from registry
    factory = STT_REGISTRY.get(provider_name)
    if not factory:
        available = ", ".join(STT_REGISTRY.keys())
        raise ValueError(
            f"Unknown STT provider: {provider_name}\n"
            f"Available providers: {available}\n\n"
            f"To add support for '{provider_name}', register it in src/providers/stt.py"
        )

    # Create and return STT instance
    logger.info(
        f"Creating STT: {provider_name} (model: {config.model}, language: {config.language})"
    )
    return factory(config, settings)
