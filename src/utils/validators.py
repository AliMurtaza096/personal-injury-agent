"""
Data validation and parsing utilities for Al-Muhami Voice AI.

Provides helpers for date parsing, location normalization, injury categorization,
language detection, and other data processing tasks.
"""

import logging
import re
from datetime import datetime
from typing import Any, Optional

logger = logging.getLogger(__name__)


def parse_date(date_string: str) -> Optional[str]:
    """
    Parse and validate a date string from user input.

    Accepts various formats and returns standardized MM/DD/YYYY format.

    Args:
        date_string: Date string from user (e.g., "yesterday", "01/15/2024", "January 15")

    Returns:
        Standardized date string in MM/DD/YYYY format, or None if invalid
    """
    if not date_string:
        return None

    # Remove extra whitespace
    date_string = date_string.strip()

    # Common date patterns
    patterns = [
        (r"(\d{1,2})/(\d{1,2})/(\d{4})", "%m/%d/%Y"),  # MM/DD/YYYY or M/D/YYYY
        (r"(\d{1,2})-(\d{1,2})-(\d{4})", "%m-%d-%Y"),  # MM-DD-YYYY
        (r"(\d{4})-(\d{1,2})-(\d{1,2})", "%Y-%m-%d"),  # YYYY-MM-DD
    ]

    for pattern, date_format in patterns:
        match = re.search(pattern, date_string)
        if match:
            try:
                parsed_date = datetime.strptime(match.group(0), date_format)
                return parsed_date.strftime("%m/%d/%Y")
            except ValueError:
                continue

    # Handle relative dates
    lower_string = date_string.lower()
    today = datetime.now()

    if "today" in lower_string:
        return today.strftime("%m/%d/%Y")
    elif "yesterday" in lower_string:
        return (today.replace(day=today.day - 1)).strftime("%m/%d/%Y")

    # Try to parse natural language dates
    try:
        # Basic month name parsing (e.g., "January 15, 2024")
        for fmt in ["%B %d, %Y", "%B %d %Y", "%b %d, %Y", "%b %d %Y"]:
            try:
                parsed_date = datetime.strptime(date_string, fmt)
                return parsed_date.strftime("%m/%d/%Y")
            except ValueError:
                continue
    except Exception as e:
        logger.warning(f"Failed to parse date '{date_string}': {e}")

    return None


def normalize_location(location_string: str) -> str:
    """
    Normalize and format location information.

    Args:
        location_string: Raw location string from user

    Returns:
        Normalized location string
    """
    if not location_string:
        return ""

    # Remove extra whitespace
    location = " ".join(location_string.split())

    # Capitalize properly
    location = location.title()

    # Common abbreviations
    abbreviations = {
        "St": "Street",
        "Ave": "Avenue",
        "Blvd": "Boulevard",
        "Rd": "Road",
        "Dr": "Drive",
        "Ln": "Lane",
        "Ct": "Court",
        "Pkwy": "Parkway",
    }

    for abbr, full in abbreviations.items():
        location = re.sub(rf"\b{abbr}\b\.?", full, location)

    return location


def categorize_injury(injury_description: str) -> dict[str, Any]:
    """
    Categorize and extract details from injury description.

    Args:
        injury_description: User's description of their injury

    Returns:
        Dictionary with injury details and severity indicators
    """
    if not injury_description:
        return {"description": "", "severity_indicators": []}

    injury_lower = injury_description.lower()

    # Severity indicators (Colossus value drivers)
    severity_indicators = []

    # Physical symptoms
    if any(word in injury_lower for word in ["fracture", "broken", "break"]):
        severity_indicators.append("fracture")
    if any(word in injury_lower for word in ["surgery", "operation", "surgical"]):
        severity_indicators.append("surgery_required")
    if any(word in injury_lower for word in ["scar", "scarring", "permanent"]):
        severity_indicators.append("permanent_damage")

    # Functional limitations
    if any(
        word in injury_lower
        for word in ["can't work", "missed work", "unable to work", "disability"]
    ):
        severity_indicators.append("work_loss")
    if any(
        word in injury_lower
        for word in ["can't sleep", "insomnia", "sleep problems", "difficulty sleeping"]
    ):
        severity_indicators.append("sleep_disruption")
    if any(word in injury_lower for word in ["dizzy", "dizziness", "vertigo"]):
        severity_indicators.append("dizziness")

    # Emotional impact
    if any(
        word in injury_lower
        for word in ["anxiety", "anxious", "panic", "worried", "scared"]
    ):
        severity_indicators.append("emotional_distress")
    if any(word in injury_lower for word in ["depressed", "depression", "sad"]):
        severity_indicators.append("depression")

    # Activities impacted
    if any(
        word in injury_lower
        for word in [
            "can't enjoy",
            "miss activities",
            "stopped",
            "can't do",
            "unable to",
        ]
    ):
        severity_indicators.append("activity_limitation")

    return {
        "description": injury_description,
        "severity_indicators": severity_indicators,
        "severity_score": len(severity_indicators),
    }


def detect_language(text: str) -> str:
    """
    Detect language from user input (simple heuristic).

    Args:
        text: User's text input

    Returns:
        Language code: 'en', 'es', or 'ar'
    """
    if not text:
        return "en"

    text_lower = text.lower()

    # Spanish indicators
    spanish_words = [
        "hola",
        "gracias",
        "sí",
        "no",
        "por favor",
        "ayuda",
        "nombre",
        "accidente",
    ]
    if any(word in text_lower for word in spanish_words):
        return "es"

    # Arabic indicators (look for Arabic script)
    if re.search(r"[\u0600-\u06FF]", text):
        return "ar"

    # Default to English
    return "en"


def format_phone_number(phone: str) -> Optional[str]:
    """
    Format phone number to standard format.

    Args:
        phone: Raw phone number string

    Returns:
        Formatted phone number (XXX) XXX-XXXX or None if invalid
    """
    if not phone:
        return None

    # Remove all non-digit characters
    digits = re.sub(r"\D", "", phone)

    # Validate length
    if len(digits) == 10:
        return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
    elif len(digits) == 11 and digits[0] == "1":
        return f"({digits[1:4]}) {digits[4:7]}-{digits[7:]}"

    return None


def validate_insurance_info(insurance_string: str) -> dict[str, Optional[str]]:
    """
    Extract and validate insurance information.

    Args:
        insurance_string: Raw insurance information from user

    Returns:
        Dictionary with parsed insurance details
    """
    if not insurance_string:
        return {"carrier": None, "policy_number": None, "has_insurance": False}

    insurance_lower = insurance_string.lower()

    # Check for common "no insurance" responses
    no_insurance_phrases = [
        "no insurance",
        "don't have",
        "no coverage",
        "uninsured",
        "none",
    ]
    if any(phrase in insurance_lower for phrase in no_insurance_phrases):
        return {"carrier": None, "policy_number": None, "has_insurance": False}

    # Common insurance carriers
    carriers = [
        "Geico",
        "State Farm",
        "Progressive",
        "Allstate",
        "USAA",
        "Liberty Mutual",
        "Farmers",
        "Nationwide",
        "AAA",
        "Travelers",
    ]

    detected_carrier = None
    for carrier in carriers:
        if carrier.lower() in insurance_lower:
            detected_carrier = carrier
            break

    return {
        "carrier": detected_carrier,
        "policy_number": None,  # Would need more sophisticated parsing
        "has_insurance": True,
        "raw_input": insurance_string,
    }
