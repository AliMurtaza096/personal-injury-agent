"""
Configuration management for Al-Muhami Voice AI Agent.

Uses Pydantic Settings for type-safe configuration loading from environment variables.
"""

import logging
from typing import Literal, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        populate_by_name=True,  # Allow using alias for env vars
    )

    # LiveKit Configuration
    livekit_url: str = Field(..., description="LiveKit server URL")
    livekit_api_key: str = Field(..., description="LiveKit API key")
    livekit_api_secret: str = Field(..., description="LiveKit API secret")

    # OpenAI Configuration
    openai_api_key: str = Field(..., description="OpenAI API key")
    openai_model: str = Field(default="gpt-4o", description="OpenAI model to use")

    # Deepgram Configuration
    deepgram_api_key: str = Field(..., description="Deepgram API key for STT")

    # ElevenLabs Configuration
    elevenlabs_api_key: str = Field(
        ..., alias="ELEVEN_API_KEY", description="ElevenLabs API key for TTS"
    )
    elevenlabs_voice_id: str = Field(
        default="21m00Tcm4TlvDq8ikWAM",  # Rachel voice
        description="ElevenLabs voice ID",
    )

    # Agent Configuration
    agent_name: str = Field(default="Al-Muhami", description="Agent name")
    default_language: Literal["en", "es", "ar"] = Field(
        default="en", description="Default language"
    )
    log_level: str = Field(default="INFO", description="Logging level")
    environment: str = Field(default="development", description="Environment")

    # Optional Provider API Keys (for alternative providers)
    # Only needed if you switch providers in config.yaml
    groq_api_key: Optional[str] = Field(
        default=None, description="Groq API key for LLM"
    )
    anthropic_api_key: Optional[str] = Field(
        default=None, description="Anthropic API key for LLM"
    )
    assemblyai_api_key: Optional[str] = Field(
        default=None, description="AssemblyAI API key for STT"
    )
    cartesia_api_key: Optional[str] = Field(
        default=None, description="Cartesia API key for TTS"
    )

    def configure_logging(self) -> None:
        """Configure logging based on log level."""
        logging.basicConfig(
            level=getattr(logging, self.log_level.upper()),
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

    def validate_api_keys(self) -> None:
        """Validate that all required API keys are present."""
        required_keys = {
            "LiveKit URL": self.livekit_url,
            "LiveKit API Key": self.livekit_api_key,
            "LiveKit API Secret": self.livekit_api_secret,
            "OpenAI API Key": self.openai_api_key,
            "Deepgram API Key": self.deepgram_api_key,
            "ElevenLabs API Key": self.elevenlabs_api_key,
        }

        missing_keys = [
            name for name, value in required_keys.items() if not value or "your_" in value
        ]

        if missing_keys:
            raise ValueError(
                f"Missing or invalid API keys: {', '.join(missing_keys)}. "
                "Please check your .env file."
            )


# Global settings instance
def get_settings() -> Settings:
    """Get application settings instance."""
    settings = Settings()  # type: ignore
    settings.configure_logging()
    return settings
