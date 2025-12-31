"""
State management for intake conversations.

Contains the IntakeState dataclass for tracking conversation metadata.
Note: Actual intake data (name, accident details, etc.) will be collected
via function calls and stored in the backend database.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from .session_logger import SessionLogger


@dataclass
class IntakeState:
    """Tracks conversation metadata for intake sessions."""

    language: str = "en"  # Detected/selected language (en, es, ar)
    language_locked: bool = False  # True after first user message detected
    session_start_time: Optional[datetime] = None
    session_logger: Optional["SessionLogger"] = None  # Session-specific logger

    def __post_init__(self):
        """Initialize session start time if not provided."""
        if self.session_start_time is None:
            self.session_start_time = datetime.now(timezone.utc)
