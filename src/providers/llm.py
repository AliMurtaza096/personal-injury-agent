"""
LLM (Large Language Model) provider factory.

Registry-based factory for creating LLM instances from configuration.
"""

import logging
from typing import Callable, Dict

from livekit.agents.llm import LLM

from ..config.settings import Settings
from .base import LLMProviderConfig
from .validation import validate_provider_installed

logger = logging.getLogger(__name__)

# Type alias for LLM factory functions
LLMFactory = Callable[[LLMProviderConfig, Settings], LLM]

# Registry mapping provider names to factory functions
LLM_REGISTRY: Dict[str, LLMFactory] = {}


def register_llm(name: str):
    """
    Decorator to register LLM factory functions.

    Usage:
        @register_llm("openai")
        def create_openai_llm(config, settings):
            ...
    """

    def decorator(func: LLMFactory) -> LLMFactory:
        LLM_REGISTRY[name] = func
        logger.debug(f"Registered LLM provider: {name}")
        return func

    return decorator


@register_llm("openai")
def create_openai_llm(config: LLMProviderConfig, settings: Settings) -> LLM:
    """Create OpenAI LLM instance."""
    from livekit.plugins import openai

    return openai.LLM(
        api_key=settings.openai_api_key,
        model=config.model,
        temperature=config.temperature,
    )


@register_llm("groq")
def create_groq_llm(config: LLMProviderConfig, settings: Settings) -> LLM:
    """Create Groq LLM instance."""
    from livekit.plugins import groq

    if not settings.groq_api_key:
        raise ValueError(
            "GROQ_API_KEY not found in .env\n"
            "Add to your .env file:\n"
            "GROQ_API_KEY=your_api_key_here\n\n"
            "Get your API key from: https://console.groq.com/keys"
        )

    return groq.LLM(
        api_key=settings.groq_api_key,
        model=config.model,
        temperature=config.temperature,
    )


@register_llm("anthropic")
def create_anthropic_llm(config: LLMProviderConfig, settings: Settings) -> LLM:
    """Create Anthropic (Claude) LLM instance."""
    from livekit.plugins import anthropic

    if not settings.anthropic_api_key:
        raise ValueError(
            "ANTHROPIC_API_KEY not found in .env\n"
            "Add to your .env file:\n"
            "ANTHROPIC_API_KEY=your_api_key_here\n\n"
            "Get your API key from: https://console.anthropic.com/"
        )

    return anthropic.LLM(
        api_key=settings.anthropic_api_key,
        model=config.model,
    )


def create_llm(config: LLMProviderConfig, settings: Settings) -> LLM:
    """
    Create LLM instance from configuration.

    Args:
        config: LLM provider configuration from config.yaml
        settings: Application settings with API keys from .env

    Returns:
        Configured LLM instance

    Raises:
        ImportError: If provider package not installed
        ValueError: If provider unknown or configuration invalid
    """
    provider_name = config.name

    # Validate provider is installed
    validate_provider_installed(provider_name, "llm")

    # Get factory function from registry
    factory = LLM_REGISTRY.get(provider_name)
    if not factory:
        available = ", ".join(LLM_REGISTRY.keys())
        raise ValueError(
            f"Unknown LLM provider: {provider_name}\n"
            f"Available providers: {available}\n\n"
            f"To add support for '{provider_name}', register it in src/providers/llm.py"
        )

    # Create and return LLM instance
    logger.info(f"Creating LLM: {provider_name} (model: {config.model})")
    return factory(config, settings)
