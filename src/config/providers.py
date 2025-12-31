"""
Provider configuration loading from YAML.

Loads and validates provider configurations from config.yaml using Pydantic.
"""

import logging
from pathlib import Path
from typing import Optional

import yaml
from pydantic import BaseModel, ValidationError

from ..providers.base import LLMProviderConfig, STTProviderConfig, TTSProviderConfig

logger = logging.getLogger(__name__)


class LLMConfig(BaseModel):
    """LLM configuration with optional fallback support."""

    primary: LLMProviderConfig
    fallback: Optional[LLMProviderConfig] = None


class STTConfig(BaseModel):
    """STT configuration with optional fallback support."""

    primary: STTProviderConfig
    fallback: Optional[STTProviderConfig] = None


class TTSConfig(BaseModel):
    """TTS configuration with optional fallback support."""

    primary: TTSProviderConfig
    fallback: Optional[TTSProviderConfig] = None


class ProvidersConfig(BaseModel):
    """Complete providers configuration from YAML."""

    llm: LLMConfig
    stt: STTConfig
    tts: TTSConfig


def get_default_providers_config() -> ProvidersConfig:
    """
    Get default providers configuration.

    This matches the current hardcoded configuration for backward compatibility.

    Returns:
        Default ProvidersConfig with OpenAI, Deepgram, and ElevenLabs
    """
    return ProvidersConfig(
        llm=LLMConfig(
            primary=LLMProviderConfig(
                name="openai",
                model="gpt-4o",
                temperature=0.7,
            )
        ),
        stt=STTConfig(
            primary=STTProviderConfig(
                name="deepgram",
                model="nova-2-general",
                language="multi",
                smart_format=True,
                punctuate=True,
            )
        ),
        tts=TTSConfig(
            primary=TTSProviderConfig(
                name="elevenlabs",
                model="eleven_turbo_v2_5",
            )
        ),
    )


def load_providers_config(config_path: str = "config.yaml") -> ProvidersConfig:
    """
    Load providers configuration from YAML file.

    Args:
        config_path: Path to config.yaml (default: "config.yaml" in project root)

    Returns:
        Validated ProvidersConfig

    Raises:
        FileNotFoundError: If config file missing (falls back to defaults)
        ValidationError: If config file is invalid
    """
    path = Path(config_path)

    # If config.yaml doesn't exist, use default configuration
    if not path.exists():
        logger.info(
            f"Config file '{config_path}' not found, using default providers "
            "(OpenAI, Deepgram, ElevenLabs)"
        )
        return get_default_providers_config()

    # Load YAML file
    try:
        with open(path) as f:
            data = yaml.safe_load(f)

        # Validate structure
        if not data or "providers" not in data:
            logger.warning(
                f"Invalid config structure in {config_path}, using defaults"
            )
            return get_default_providers_config()

        # Parse and validate with Pydantic
        config = ProvidersConfig(**data["providers"])

        logger.info(f"Loaded provider configuration from {config_path}")
        logger.debug(f"  LLM: {config.llm.primary.name} ({config.llm.primary.model})")
        logger.debug(f"  STT: {config.stt.primary.name} ({config.stt.primary.model})")
        logger.debug(f"  TTS: {config.tts.primary.name} ({config.tts.primary.model})")

        if config.llm.fallback:
            logger.debug(
                f"  LLM Fallback: {config.llm.fallback.name} ({config.llm.fallback.model})"
            )

        return config

    except ValidationError as e:
        logger.error(f"Invalid provider configuration in {config_path}:")
        logger.error(str(e))
        raise ValueError(
            f"Invalid config.yaml:\n{e}\n\n"
            f"Check your config.yaml against the schema in config.yaml.example"
        )

    except Exception as e:
        logger.error(f"Error loading config from {config_path}: {e}")
        raise
