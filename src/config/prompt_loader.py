"""
Dynamic prompt loading for multi-language support.

This module provides utilities to load language-specific prompts, templates,
and tool descriptions based on the detected or selected language.
"""

import logging
from typing import Any, Dict

from . import prompts_ar, prompts_en, prompts_es

logger = logging.getLogger(__name__)

# Mapping of language codes to their respective prompt modules
PROMPT_MODULES = {
    "en": prompts_en,
    "es": prompts_es,
    "ar": prompts_ar,
}


def get_prompts_for_language(language: str) -> Dict[str, Any]:
    """
    Load all prompts for a specific language.

    Args:
        language: Language code (en, es, ar)

    Returns:
        Dictionary containing all prompts for the language:
        - system_prompt: Main system instruction for the LLM
        - greetings: Initial and post-detection greetings
        - injury_questions: Follow-up questions for injury details
        - templates: Conversation templates (empathy, clarification, etc.)
        - guardrails: Responses for restricted topics

    Defaults to English if language not supported.
    """
    # Get the module for the requested language, default to English
    module = PROMPT_MODULES.get(language, prompts_en)

    if language not in PROMPT_MODULES:
        logger.warning(
            f"Language '{language}' not found in PROMPT_MODULES, using English"
        )

    language_upper = language.upper()

    try:
        return {
            "system_prompt": getattr(
                module, f"INTAKE_SYSTEM_PROMPT_{language_upper}"
            ),
            "greetings": getattr(module, f"GREETINGS_{language_upper}"),
            "injury_questions": getattr(
                module, f"INJURY_DETAIL_QUESTIONS_{language_upper}"
            ),
            "templates": getattr(module, f"CONVERSATION_TEMPLATES_{language_upper}"),
            "guardrails": getattr(module, f"GUARDRAIL_RESPONSES_{language_upper}"),
        }
    except AttributeError as e:
        logger.error(
            f"Missing prompt attribute for language '{language}': {e}. "
            "Falling back to English."
        )
        # Fallback to English
        return get_prompts_for_language("en")


def get_system_prompt(language: str) -> str:
    """
    Get system prompt for a specific language.

    Args:
        language: Language code (en, es, ar)

    Returns:
        System prompt string
    """
    prompts = get_prompts_for_language(language)
    return prompts["system_prompt"]


def get_initial_greeting(language: str) -> str:
    """
    Get initial greeting for a specific language.

    Args:
        language: Language code (en, es, ar)

    Returns:
        Initial greeting string
    """
    prompts = get_prompts_for_language(language)
    return prompts["greetings"]["initial"]


def get_post_detection_greeting(language: str) -> str:
    """
    Get post-detection greeting for a specific language.

    This greeting is used after language detection to acknowledge
    the detected language.

    Args:
        language: Language code (en, es, ar)

    Returns:
        Post-detection greeting string
    """
    prompts = get_prompts_for_language(language)
    return prompts["greetings"]["post_detection"]


def get_tool_descriptions_for_language(language: str) -> Dict[str, Any]:
    """
    Get function tool descriptions for a specific language.

    Args:
        language: Language code (en, es, ar)

    Returns:
        Dictionary mapping tool names to their descriptions and parameters
    """
    module = PROMPT_MODULES.get(language, prompts_en)

    if language not in PROMPT_MODULES:
        logger.warning(
            f"Language '{language}' not found in PROMPT_MODULES for tools, "
            "using English"
        )

    language_upper = language.upper()

    try:
        return getattr(module, f"TOOL_DESCRIPTIONS_{language_upper}")
    except AttributeError as e:
        logger.error(
            f"Missing tool descriptions for language '{language}': {e}. "
            "Falling back to English."
        )
        return getattr(prompts_en, "TOOL_DESCRIPTIONS_EN")
