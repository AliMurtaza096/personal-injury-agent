"""
IntakeAssistant - Al-Muhami Personal Injury Intake Specialist.

This module contains the main Agent class that defines the behavior and personality
of the intake assistant with multi-language support and automatic language detection.
"""

import logging
from datetime import datetime
from typing import AsyncIterable, Optional

from livekit import rtc
from livekit.agents import Agent, llm, stt
from livekit.agents.llm import ChatContext, ChatMessage, FunctionTool

from ..config.prompt_loader import get_prompts_for_language
from ..config.settings import Settings
from ..utils.language_detector import (
    detect_language_from_text,
    get_tts_language_code,
    normalize_language_code,
)
from ..utils.state import IntakeState

logger = logging.getLogger(__name__)


class IntakeAssistant(Agent):
    """
    Al-Muhami Voice AI Assistant for Personal Injury Intake.

    This agent conducts initial consultations with accident victims following
    the "Short Form" intake process to collect essential information.

    Features:
    - Automatic language detection from first user message
    - Dynamic prompt and tool injection based on detected language
    - Support for English, Spanish, and Arabic
    """

    def __init__(self, settings: Settings) -> None:
        """
        Initialize the Intake Assistant.

        Args:
            settings: Application settings with API keys and configuration
        """
        # Initialize with English system prompt by default
        initial_prompts = get_prompts_for_language("en")
        super().__init__(instructions=initial_prompts["system_prompt"])

        self.settings = settings
        self.state = IntakeState()

        # Language detection state
        self._pending_detected_language: Optional[str] = None
        self._current_prompts = initial_prompts

        logger.info(
            f"Initialized IntakeAssistant with default language: {settings.default_language}"
        )

    async def stt_node(
        self,
        audio: AsyncIterable[rtc.AudioFrame],
        model_settings,
    ) -> Optional[AsyncIterable[stt.SpeechEvent]]:
        """
        Override STT node to capture detected language from speech events.

        This method intercepts STT events to extract the detected language
        when using Deepgram with language="multi" mode.

        Args:
            audio: Audio frames from the user
            model_settings: STT model settings

        Yields:
            Speech events with transcriptions
        """
        # Use default STT processing
        async for event in Agent.default.stt_node(self, audio, model_settings):
            # Capture detected language from FINAL_TRANSCRIPT events
            if event.type == stt.SpeechEventType.FINAL_TRANSCRIPT:
                if event.alternatives and len(event.alternatives) > 0:
                    speech_data = event.alternatives[0]

                    # Debug: Log what we received from STT
                    transcript_text = speech_data.text if hasattr(speech_data, 'text') else str(speech_data)

                    # Debug: Log all attributes of speech_data to find language
                    logger.debug(f"speech_data attributes: {dir(speech_data)}")
                    logger.debug(f"speech_data type: {type(speech_data)}")

                    # Try to get language from various possible locations
                    detected_lang = None

                    # Try speech_data.language - log the actual value
                    if hasattr(speech_data, "language"):
                        lang_value = speech_data.language
                        logger.debug(f"speech_data.language value: '{lang_value}' (type: {type(lang_value)})")
                        if lang_value:  # Not empty
                            detected_lang = lang_value
                            logger.debug(f"Found language in speech_data.language: {detected_lang}")

                    # Try event.language (sometimes at event level)
                    elif hasattr(event, "language") and event.language:
                        detected_lang = event.language
                        logger.debug(f"Found language in event.language: {detected_lang}")

                    # Try getting from metadata or other fields
                    elif hasattr(speech_data, "metadata") and speech_data.metadata:
                        logger.debug(f"speech_data.metadata: {speech_data.metadata}")
                        if isinstance(speech_data.metadata, dict) and "language" in speech_data.metadata:
                            detected_lang = speech_data.metadata["language"]
                            logger.debug(f"Found language in metadata: {detected_lang}")

                    if detected_lang:
                        # Only store if language not yet locked
                        if not self.state.language_locked:
                            self._pending_detected_language = detected_lang
                            logger.info(
                                f"STT Event - Language: '{detected_lang}', "
                                f"Transcript: '{transcript_text}', "
                                f"Locked: {self.state.language_locked}"
                            )
                    else:
                        logger.warning(
                            f"STT Event - No language detected in speech_data, "
                            f"Transcript: '{transcript_text}'"
                        )

            yield event

    async def on_user_turn_completed(
        self, turn_ctx: ChatContext, new_message: ChatMessage
    ) -> None:
        """
        Called after each user turn completes. Handles language detection on first turn.

        This is where we detect the language from the first user message and
        switch prompts, tools, and TTS accordingly.

        Args:
            turn_ctx: Chat context with conversation history
            new_message: The new message from the user
        """
        # Only process if language not yet locked
        if not self.state.language_locked:
            # Get message text (text_content is a property, not a method)
            message_text = new_message.text_content if hasattr(new_message, 'text_content') else str(new_message.content)

            # Skip empty or very short messages (require at least 5 characters for better detection)
            if not message_text or len(message_text.strip()) < 5:
                logger.debug(
                    f"First message too short ({len(message_text.strip()) if message_text else 0} chars), "
                    f"waiting for next turn. Message: '{message_text}'"
                )
                return

            # Get detected language from STT
            detected_lang = self._pending_detected_language

            if not detected_lang:
                logger.warning(
                    f"No language detected from STT for message: '{message_text}', "
                    f"defaulting to English"
                )
                detected_lang = "en"
            else:
                logger.info(
                    f"STT detected language: '{detected_lang}' for message: '{message_text}'"
                )

            # Normalize STT language (es-419 → es, en-US → en, ar-SA → ar)
            normalized_lang = normalize_language_code(detected_lang)

            # Fallback: If Deepgram detected English, check transcript text for Arabic/Spanish characters
            # This helps when Deepgram transcribes Arabic phonetically as English
            if normalized_lang == "en":
                text_detected_lang = detect_language_from_text(message_text)
                if text_detected_lang:
                    logger.info(
                        f"Text-based detection overriding STT: '{detected_lang}' → '{text_detected_lang}' "
                        f"for message: '{message_text}'"
                    )
                    normalized_lang = text_detected_lang

            # Lock language in state
            self.state.language = normalized_lang
            self.state.language_locked = True

            logger.info(
                f"Language locked to: {normalized_lang} (detected: {detected_lang})"
            )

            # Switch to detected language if not English
            if normalized_lang != "en":
                await self._switch_language(normalized_lang)

            # Clear pending detection
            self._pending_detected_language = None

    async def _switch_language(self, language: str) -> None:
        """
        Switch to detected language by updating prompts, tools, and TTS.

        Args:
            language: Normalized language code (en, es, ar)
        """
        logger.info(f"Switching to language: {language}")

        # Load language-specific prompts
        prompts = get_prompts_for_language(language)
        self._current_prompts = prompts

        # Update TTS language for better pronunciation
        if self.session and self.session.tts is not None:
            tts_lang_code = get_tts_language_code(language)
            try:
                self.session.tts.update_options(language=tts_lang_code)
                logger.info(f"Updated TTS language to: {tts_lang_code}")
            except Exception as e:
                logger.warning(f"Failed to update TTS language: {e}")

        # Update function tools with translated descriptions (if any tools exist)
        if self.tools:
            await self._update_tools_for_language(language)

        # Say post-detection greeting in detected language
        if self.session:
            await self.session.say(prompts["greetings"]["post_detection"])

    async def _update_tools_for_language(self, language: str) -> None:
        """
        Update function tool descriptions for the detected language.

        Note: This is a placeholder for when function tools are implemented.
        Currently, no function tools are defined in the agent.

        Args:
            language: Normalized language code (en, es, ar)
        """
        # TODO: Implement when function tools are added
        # For now, just log that we would update tools
        logger.info(
            f"Tool translation for language '{language}' - placeholder (no tools defined yet)"
        )

        # Example implementation for when tools are added:
        # from ..config.prompt_loader import get_tool_descriptions_for_language
        #
        # tool_descriptions = get_tool_descriptions_for_language(language)
        # new_tools = []
        #
        # for tool in self.tools:
        #     if tool.name in tool_descriptions:
        #         tool_desc = tool_descriptions[tool.name]
        #         # Create new FunctionTool with translated metadata
        #         # ... (see plan for full implementation)
        #
        # self.update_tools(new_tools)

    async def llm_node(
        self,
        chat_ctx: llm.ChatContext,
        tools: list[FunctionTool],
        model_settings,
    ) -> AsyncIterable[llm.ChatChunk]:
        """
        Override LLM node to inject language-specific system prompt.

        This ensures that when the language is switched, the LLM uses the
        correct language-specific instructions.

        Args:
            chat_ctx: Chat context with conversation history
            tools: Available function tools
            model_settings: LLM model settings

        Yields:
            LLM response chunks
        """
        # Update agent instructions if language switched
        if self.state.language_locked and self.state.language != "en":
            prompts = get_prompts_for_language(self.state.language)
            # Update the agent's instructions using the update method
            await self.update_instructions(prompts["system_prompt"])
            logger.debug(f"Updated agent instructions to {self.state.language}")

        # Continue with default LLM processing
        async for chunk in Agent.default.llm_node(self, chat_ctx, tools, model_settings):
            yield chunk

    async def on_exit(self) -> None:
        """Called when the agent exits the session."""
        logger.info("Agent exited session")
        logger.info(
            f"Session duration: {datetime.utcnow() - self.state.session_start_time}"
        )
        logger.info(f"Language used: {self.state.language}")
        logger.info(f"Language locked: {self.state.language_locked}")
