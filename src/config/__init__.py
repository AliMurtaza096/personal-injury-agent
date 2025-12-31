"""
Configuration management for Al-Muhami Voice AI.

Contains settings, prompts, and configuration utilities.
"""

from .prompts import (
    CONVERSATION_TEMPLATES,
    GREETINGS,
    GUARDRAIL_RESPONSES,
    INJURY_DETAIL_QUESTIONS,
    INTAKE_SYSTEM_PROMPT,
)
from .settings import Settings, get_settings

__all__ = [
    "Settings",
    "get_settings",
    "INTAKE_SYSTEM_PROMPT",
    "GREETINGS",
    "INJURY_DETAIL_QUESTIONS",
    "CONVERSATION_TEMPLATES",
    "GUARDRAIL_RESPONSES",
]
