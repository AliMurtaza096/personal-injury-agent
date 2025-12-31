"""Language detection and normalization utilities."""

import logging

logger = logging.getLogger(__name__)

# Language code mapping for normalization
LANGUAGE_CODE_MAPPING = {
    # English variants
    "en": "en",
    "en-US": "en",
    "en-GB": "en",
    "en-AU": "en",
    "en-IN": "en",
    "en-NZ": "en",
    "en-CA": "en",
    # Spanish variants
    "es": "es",
    "es-419": "es",  # Latin American Spanish
    "es-ES": "es",  # European Spanish
    "es-MX": "es",  # Mexican Spanish
    "es-AR": "es",  # Argentine Spanish
    "es-CL": "es",  # Chilean Spanish
    "es-CO": "es",  # Colombian Spanish
    # Arabic variants
    "ar": "ar",
    "ar-SA": "ar",  # Saudi Arabic
    "ar-EG": "ar",  # Egyptian Arabic
    "ar-AE": "ar",  # UAE Arabic
    "ar-DZ": "ar",  # Algerian Arabic
    "ar-MA": "ar",  # Moroccan Arabic
}

# TTS language codes for ElevenLabs
TTS_LANGUAGE_CODES = {
    "en": "en",
    "es": "es",
    "ar": "ar",
}


def detect_language_from_text(text: str) -> str:
    """
    Detect language from transcript text using character analysis.

    This is a fallback/enhancement to STT language detection.

    Args:
        text: Transcript text from STT

    Returns:
        Detected language code (en, es, ar) or None if uncertain
    """
    if not text:
        return None

    # Check for Arabic script (Unicode range: 0600-06FF)
    arabic_chars = sum(1 for char in text if '\u0600' <= char <= '\u06FF')
    if arabic_chars > 0:
        return "ar"

    # Check for Spanish-specific characters
    spanish_chars = sum(1 for char in text if char in 'áéíóúñÁÉÍÓÚÑ¿¡')
    if spanish_chars > 0:
        return "es"

    # Common Spanish words (if no accents detected)
    spanish_words = ['hola', 'gracias', 'por favor', 'buenos', 'dias', 'noches', 'señor', 'señora']
    text_lower = text.lower()
    if any(word in text_lower for word in spanish_words):
        return "es"

    # Common Arabic words (romanized)
    arabic_words = ['ahlan', 'marhaba', 'shukran', 'sabah', 'masa']
    if any(word in text_lower for word in arabic_words):
        return "ar"

    return None


def normalize_language_code(detected_code: str) -> str:
    """
    Normalize detected language code to en/es/ar.

    Args:
        detected_code: Language code from Deepgram (e.g., "es-419", "en-US")

    Returns:
        Normalized code: "en", "es", or "ar"

    Fallback to "en" if unrecognized.
    """
    if not detected_code:
        logger.warning("Empty language code received, defaulting to English")
        return "en"

    # Try exact match first
    normalized = LANGUAGE_CODE_MAPPING.get(detected_code)
    if normalized:
        return normalized

    # Try base language (e.g., "fr-CA" → "fr")
    base_lang = detected_code.split("-")[0] if "-" in detected_code else detected_code
    normalized = LANGUAGE_CODE_MAPPING.get(base_lang)

    if normalized and normalized in ["en", "es", "ar"]:
        return normalized

    # Unsupported language, fallback to English
    logger.warning(
        f"Unsupported language '{detected_code}' detected, falling back to English"
    )
    return "en"


def get_tts_language_code(language: str) -> str:
    """
    Get TTS provider language code from normalized language.

    Args:
        language: Normalized language code (en, es, ar)

    Returns:
        TTS language code
    """
    return TTS_LANGUAGE_CODES.get(language, "en")
