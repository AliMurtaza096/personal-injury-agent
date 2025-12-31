"""
Base provider configuration models.

Contains Pydantic models for provider configurations that are loaded from config.yaml.
"""

from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class ProviderConfigBase(BaseModel):
    """Base configuration for any provider."""

    model_config = ConfigDict(extra="allow")  # Allow provider-specific fields

    name: str = Field(..., description="Provider name (e.g., 'openai', 'groq')")
    model: str = Field(..., description="Model identifier")


class LLMProviderConfig(ProviderConfigBase):
    """LLM provider configuration."""

    temperature: Optional[float] = Field(
        default=0.7, description="Temperature for response generation"
    )


class STTProviderConfig(ProviderConfigBase):
    """STT (Speech-to-Text) provider configuration."""

    language: Optional[str] = Field(
        default="en", description="Language code (e.g., 'en', 'multi')"
    )
    smart_format: Optional[bool] = Field(
        default=True, description="Enable smart formatting"
    )
    punctuate: Optional[bool] = Field(default=True, description="Enable punctuation")


class TTSProviderConfig(ProviderConfigBase):
    """TTS (Text-to-Speech) provider configuration."""

    voice: Optional[str] = Field(default=None, description="Voice ID or identifier")
