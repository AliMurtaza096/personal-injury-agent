"""
Session logging and metrics tracking for voice AI sessions.

This module provides functionality for:
- Unique session identification
- File-based logging per session
- Timing metrics for each component (STT, LLM, TTS, EOU)
- Transcription saving in JSONL format
- Per-turn latency tracking in JSONL format

Following industry best practices:
- JSONL format for machine-readable data
- Correlation IDs (session_id, turn_id) across all files
- UTC timestamps
- Separation of concerns: transcripts, metrics, and system logs
"""

import asyncio
import json
import logging
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from uuid import uuid4

try:
    import aiofiles
except ImportError:
    aiofiles = None


@dataclass
class ComponentMetrics:
    """Tracks timing metrics for a single component."""

    component_name: str
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    duration_seconds: Optional[float] = None

    def start(self) -> None:
        """Start timing this component."""
        import time
        self.start_time = time.time()

    def end(self) -> None:
        """End timing and calculate duration in seconds."""
        import time
        self.end_time = time.time()
        if self.start_time:
            # Round to 3 decimal places (millisecond precision)
            self.duration_seconds = round(self.end_time - self.start_time, 3)

    def __str__(self) -> str:
        """Format metrics as readable string."""
        if self.duration_seconds is not None:
            return f"{self.component_name}: {self.duration_seconds:.3f}s"
        return f"{self.component_name}: pending"


@dataclass
class TurnMetrics:
    """Tracks metrics for a complete conversation turn."""

    turn_number: int
    user_text: str = ""
    assistant_text: str = ""
    start_time: Optional[float] = None
    end_time: Optional[float] = None
    total_latency_seconds: Optional[float] = None

    # Component timings
    stt_metrics: Optional[ComponentMetrics] = None
    llm_metrics: Optional[ComponentMetrics] = None
    tts_metrics: Optional[ComponentMetrics] = None
    eou_metrics: Optional[ComponentMetrics] = None  # End of utterance detection

    def start_turn(self) -> None:
        """Start timing the entire turn."""
        import time
        self.start_time = time.time()

    def end_turn(self) -> None:
        """End timing and calculate total latency in seconds."""
        import time
        self.end_time = time.time()
        if self.start_time:
            # Round to 3 decimal places
            self.total_latency_seconds = round(self.end_time - self.start_time, 3)

    def get_summary(self) -> str:
        """Get a formatted summary of all metrics."""
        lines = [
            f"\n{'='*80}",
            f"Turn {self.turn_number} Metrics Summary",
            f"{'='*80}",
            f"User: {self.user_text[:100]}{'...' if len(self.user_text) > 100 else ''}",
            f"Assistant: {self.assistant_text[:100]}{'...' if len(self.assistant_text) > 100 else ''}",
            f"\nComponent Timings:",
        ]

        if self.stt_metrics and self.stt_metrics.duration_seconds is not None:
            lines.append(f"  STT: {self.stt_metrics.duration_seconds:.3f}s")
        if self.eou_metrics and self.eou_metrics.duration_seconds is not None:
            lines.append(f"  EOU: {self.eou_metrics.duration_seconds:.3f}s")
        if self.llm_metrics and self.llm_metrics.duration_seconds is not None:
            lines.append(f"  LLM: {self.llm_metrics.duration_seconds:.3f}s")
        if self.tts_metrics and self.tts_metrics.duration_seconds is not None:
            lines.append(f"  TTS: {self.tts_metrics.duration_seconds:.3f}s")

        if self.total_latency_seconds is not None:
            lines.append(f"\nTotal Turn Latency: {self.total_latency_seconds:.3f}s")

        lines.append(f"{'='*80}\n")
        return "\n".join(lines)


class SessionLogger:
    """
    Manages session-specific logging with unique session IDs.

    Creates separate log files and transcription files for each session.
    Uses async file I/O for non-blocking writes.
    """

    def __init__(self, room_name: str, base_logs_dir: str = "logs"):
        """
        Initialize session logger.

        Args:
            room_name: LiveKit room name
            base_logs_dir: Base directory for all logs
        """
        # Generate unique session ID
        self.session_id = f"{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid4().hex[:8]}"
        self.room_name = room_name
        self.start_time = datetime.now(timezone.utc)

        # Create session directory
        self.session_dir = Path(base_logs_dir) / "sessions" / self.session_id
        self.session_dir.mkdir(parents=True, exist_ok=True)

        # Create JSONL files for machine-readable data
        self.transcription_file = self.session_dir / "transcript.jsonl"
        self.metrics_file = self.session_dir / "performance.jsonl"

        # Set up file logger for system logs
        self.logger = self._setup_file_logger()

        # Track turns
        self.current_turn: Optional[TurnMetrics] = None
        self.turn_counter = 0
        self.all_turns: list[TurnMetrics] = []

        # Async write queue for non-blocking I/O
        self.write_queue = None
        self.write_task = None
        self.use_async = False

        # Start async write loop if aiofiles is available and event loop is running
        if aiofiles is not None:
            try:
                # Check if event loop is running
                asyncio.get_running_loop()
                # Event loop is available - enable async mode
                self.use_async = True
                self.write_queue = asyncio.Queue()
                self.write_task = asyncio.create_task(self._async_write_loop())
            except RuntimeError:
                # No event loop running - use synchronous writes
                pass

        # Log session start in system logs
        self.logger.info(f"{'='*80}")
        self.logger.info(f"New Session Started")
        self.logger.info(f"{'='*80}")
        self.logger.info(f"Session ID: {self.session_id}")
        self.logger.info(f"Room Name: {room_name}")
        self.logger.info(f"Start Time: {self.start_time}")
        self.logger.info(f"Session Directory: {self.session_dir}")
        self.logger.info(f"Async I/O: {'Enabled' if self.use_async else 'Disabled (install aiofiles)'}")
        self.logger.info(f"{'='*80}\n")

        # Initialize JSONL files (they start empty, each line will be a JSON object)
        # Create empty files
        self.transcription_file.touch()
        self.metrics_file.touch()

    def _setup_file_logger(self) -> logging.Logger:
        """Set up file-based logger for this session."""
        logger = logging.getLogger(f"session.{self.session_id}")
        logger.setLevel(logging.DEBUG)

        # Prevent propagation to root logger to avoid duplicate entries
        # (since we're also adding a handler to root logger below)
        logger.propagate = False

        # Create file handler
        log_file = self.session_dir / "session.log"
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)

        # Create formatter with logger name to identify source
        formatter = logging.Formatter(
            fmt="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"
        )
        file_handler.setFormatter(formatter)

        # Add handler to session logger
        logger.addHandler(file_handler)

        # ALSO add handler to root logger to capture ALL Python logs
        # This captures LiveKit framework logs and all library logs
        root_logger = logging.getLogger()

        # Create separate handler for root logger
        root_file_handler = logging.FileHandler(log_file, encoding="utf-8")
        root_file_handler.setLevel(logging.DEBUG)
        root_file_handler.setFormatter(formatter)
        root_logger.addHandler(root_file_handler)

        # Store reference to remove on cleanup
        self._root_log_handler = root_file_handler

        return logger

    async def _async_write_loop(self):
        """Background loop for async file writing."""
        try:
            while True:
                item = await self.write_queue.get()
                if item is None:  # Shutdown signal
                    break

                file_path, content = item

                try:
                    async with aiofiles.open(file_path, "a", encoding="utf-8") as f:
                        await f.write(content + "\n")
                        await f.flush()
                except Exception as e:
                    self.logger.error(f"Async write failed for {file_path}: {e}")

                self.write_queue.task_done()

        except Exception as e:
            self.logger.error(f"Async write loop failed: {e}", exc_info=True)

    def _write_jsonl(self, file_path: Path, data: dict):
        """Write JSONL data to file (async if available, sync otherwise)."""
        json_line = json.dumps(data)

        if self.use_async:
            # Queue for async writing
            self.write_queue.put_nowait((str(file_path), json_line))
        else:
            # Fallback to sync writing
            with open(file_path, "a", encoding="utf-8") as f:
                f.write(json_line + "\n")

    def start_new_turn(self) -> TurnMetrics:
        """Start a new conversation turn."""
        self.turn_counter += 1
        self.current_turn = TurnMetrics(turn_number=self.turn_counter)
        self.current_turn.start_turn()
        self.logger.info(f"\n{'='*80}")
        self.logger.info(f"Turn {self.turn_counter} Started")
        self.logger.info(f"{'='*80}")
        return self.current_turn

    def end_current_turn(self) -> None:
        """End the current conversation turn and log metrics in JSONL format."""
        if self.current_turn:
            self.current_turn.end_turn()

            # Log metrics summary to system log
            summary = self.current_turn.get_summary()
            self.logger.info(summary)

            # Ensure text fields are strings before JSON serialization
            user_text = str(self.current_turn.user_text) if self.current_turn.user_text else ""
            assistant_text = str(self.current_turn.assistant_text) if self.current_turn.assistant_text else ""

            # Filter out async_generator representations
            if assistant_text.startswith("<async_generator"):
                assistant_text = ""

            # Save to metrics file in JSONL format
            metrics_entry = {
                "session_id": self.session_id,
                "turn_id": self.current_turn.turn_number,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "user_text": user_text,
                "assistant_text": assistant_text,
                "stt_latency_seconds": self.current_turn.stt_metrics.duration_seconds if self.current_turn.stt_metrics else None,
                "eou_latency_seconds": self.current_turn.eou_metrics.duration_seconds if self.current_turn.eou_metrics else None,
                "llm_latency_seconds": self.current_turn.llm_metrics.duration_seconds if self.current_turn.llm_metrics else None,
                "llm_ttft_seconds": None,  # TODO: Implement Time To First Token tracking
                "tts_latency_seconds": self.current_turn.tts_metrics.duration_seconds if self.current_turn.tts_metrics else None,
                "tts_ttfb_seconds": None,  # TODO: Implement Time To First Byte tracking
                "total_latency_seconds": self.current_turn.total_latency_seconds
            }

            self._write_jsonl(self.metrics_file, metrics_entry)

            # Save turn
            self.all_turns.append(self.current_turn)
            self.current_turn = None

    def log_stt_start(self) -> ComponentMetrics:
        """Log start of STT processing."""
        if not self.current_turn:
            self.start_new_turn()

        metrics = ComponentMetrics(component_name="STT")
        metrics.start()
        self.current_turn.stt_metrics = metrics
        self.logger.debug("STT processing started")
        return metrics

    def log_stt_end(self, text: str) -> None:
        """Log end of STT processing and save transcription in JSONL format."""
        if self.current_turn and self.current_turn.stt_metrics:
            self.current_turn.stt_metrics.end()

            # Ensure text is a string
            text_str = str(text) if text else ""
            self.current_turn.user_text = text_str

            duration = self.current_turn.stt_metrics.duration_seconds
            self.logger.info(f"STT completed in {duration:.3f}s: {text_str}")

            # Save to transcription file in JSONL format
            transcript_entry = {
                "session_id": self.session_id,
                "turn_id": self.current_turn.turn_number,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "role": "user",
                "text": text_str
            }

            self._write_jsonl(self.transcription_file, transcript_entry)

    def log_eou_start(self) -> ComponentMetrics:
        """Log start of End of Utterance detection."""
        if not self.current_turn:
            self.start_new_turn()

        metrics = ComponentMetrics(component_name="EOU")
        metrics.start()
        self.current_turn.eou_metrics = metrics
        self.logger.debug("EOU detection started")
        return metrics

    def log_eou_end(self) -> None:
        """Log end of EOU detection."""
        if self.current_turn and self.current_turn.eou_metrics:
            self.current_turn.eou_metrics.end()
            duration = self.current_turn.eou_metrics.duration_seconds
            self.logger.info(f"EOU detected in {duration:.3f}s")

    def log_llm_start(self) -> ComponentMetrics:
        """Log start of LLM processing."""
        if not self.current_turn:
            self.start_new_turn()

        metrics = ComponentMetrics(component_name="LLM")
        metrics.start()
        self.current_turn.llm_metrics = metrics
        self.logger.debug("LLM processing started")
        return metrics

    def log_llm_end(self, response: str = "") -> None:
        """Log end of LLM processing."""
        if self.current_turn and self.current_turn.llm_metrics:
            self.current_turn.llm_metrics.end()
            self.current_turn.assistant_text = response

            duration = self.current_turn.llm_metrics.duration_seconds
            self.logger.info(f"LLM completed in {duration:.3f}s: {response[:100]}{'...' if len(response) > 100 else ''}")

    def log_tts_start(self) -> ComponentMetrics:
        """Log start of TTS processing."""
        if not self.current_turn:
            self.start_new_turn()

        metrics = ComponentMetrics(component_name="TTS")
        metrics.start()
        self.current_turn.tts_metrics = metrics
        self.logger.debug("TTS processing started")
        return metrics

    def log_tts_end(self, text: str = "") -> None:
        """Log end of TTS processing and save transcription in JSONL format."""
        if self.current_turn and self.current_turn.tts_metrics:
            self.current_turn.tts_metrics.end()

            # Ensure text is a string
            text_str = str(text) if text else ""

            # Only set assistant_text if it hasn't been set by LLM
            # (Don't overwrite with async_generator string representation)
            if text_str and not self.current_turn.assistant_text and not text_str.startswith("<async_generator"):
                self.current_turn.assistant_text = text_str

            duration = self.current_turn.tts_metrics.duration_seconds
            self.logger.info(f"TTS completed in {duration:.3f}s")

            # Ensure assistant_text is a string before JSON serialization
            assistant_text = str(self.current_turn.assistant_text) if self.current_turn.assistant_text else ""

            # Only save to transcription file if we have actual text (not async_generator)
            if assistant_text and not assistant_text.startswith("<async_generator"):
                # Save to transcription file in JSONL format
                transcript_entry = {
                    "session_id": self.session_id,
                    "turn_id": self.current_turn.turn_number,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "role": "assistant",
                    "text": assistant_text
                }

                self._write_jsonl(self.transcription_file, transcript_entry)

    def log_info(self, message: str) -> None:
        """Log info message."""
        self.logger.info(message)

    def log_debug(self, message: str) -> None:
        """Log debug message."""
        self.logger.debug(message)

    def log_warning(self, message: str) -> None:
        """Log warning message."""
        self.logger.warning(message)

    def log_error(self, message: str, exc_info: bool = False) -> None:
        """Log error message."""
        self.logger.error(message, exc_info=exc_info)

    def log_user_transcript(self, text: str) -> None:
        """Log user transcript immediately to JSONL file."""
        if not text or not text.strip():
            return

        # Ensure we have a current turn
        if not self.current_turn:
            self.start_new_turn()

        # Set user text on current turn (for metrics)
        self.current_turn.user_text = text

        # Write to transcripts file immediately
        transcript_entry = {
            "session_id": self.session_id,
            "turn_id": self.current_turn.turn_number,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "role": "user",
            "text": text
        }
        self._write_jsonl(self.transcription_file, transcript_entry)
        self.logger.info(f"USER: {text[:100]}{'...' if len(text) > 100 else ''}")

    def log_assistant_transcript(self, text: str) -> None:
        """Log assistant transcript immediately to JSONL file."""
        if not text or not text.strip():
            return

        # Ensure we have a current turn
        if not self.current_turn:
            self.start_new_turn()

        # Set assistant text on current turn (for metrics)
        self.current_turn.assistant_text = text

        # Write to transcripts file immediately
        transcript_entry = {
            "session_id": self.session_id,
            "turn_id": self.current_turn.turn_number,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "role": "assistant",
            "text": text
        }
        self._write_jsonl(self.transcription_file, transcript_entry)
        self.logger.info(f"ASSISTANT: {text[:100]}{'...' if len(text) > 100 else ''}")

    def close_session(self, language: str = "en") -> None:
        """Close the session and write summary in JSONL format."""
        end_time = datetime.now(timezone.utc)
        duration_seconds = (end_time - self.start_time).total_seconds()

        # Write session summary to system log
        self.logger.info(f"\n{'='*80}")
        self.logger.info(f"Session Ended")
        self.logger.info(f"{'='*80}")
        self.logger.info(f"Session ID: {self.session_id}")
        self.logger.info(f"Total Duration: {duration_seconds:.2f}s")
        self.logger.info(f"Total Turns: {len(self.all_turns)}")
        self.logger.info(f"Language: {language}")
        self.logger.info(f"End Time: {end_time}")
        self.logger.info(f"{'='*80}\n")

        # Calculate average latencies
        avg_stt = None
        avg_llm = None
        avg_tts = None
        avg_total = None

        if self.all_turns:
            stt_values = [t.stt_metrics.duration_seconds for t in self.all_turns if t.stt_metrics and t.stt_metrics.duration_seconds]
            llm_values = [t.llm_metrics.duration_seconds for t in self.all_turns if t.llm_metrics and t.llm_metrics.duration_seconds]
            tts_values = [t.tts_metrics.duration_seconds for t in self.all_turns if t.tts_metrics and t.tts_metrics.duration_seconds]
            total_values = [t.total_latency_seconds for t in self.all_turns if t.total_latency_seconds]

            avg_stt = round(sum(stt_values) / len(stt_values), 3) if stt_values else None
            avg_llm = round(sum(llm_values) / len(llm_values), 3) if llm_values else None
            avg_tts = round(sum(tts_values) / len(tts_values), 3) if tts_values else None
            avg_total = round(sum(total_values) / len(total_values), 3) if total_values else None

            # Log summary to system log
            summary_lines = [
                f"{'='*80}",
                "Session Performance Summary",
                f"{'='*80}",
                f"Total Turns: {len(self.all_turns)}"
            ]

            if avg_stt is not None:
                summary_lines.append(f"Average STT Latency: {avg_stt:.3f}s")
            if avg_llm is not None:
                summary_lines.append(f"Average LLM Latency: {avg_llm:.3f}s")
            if avg_tts is not None:
                summary_lines.append(f"Average TTS Latency: {avg_tts:.3f}s")
            if avg_total is not None:
                summary_lines.append(f"Average Total Turn Latency: {avg_total:.3f}s")

            summary_lines.append(f"{'='*80}")
            summary = "\n" + "\n".join(summary_lines) + "\n"

            self.logger.info(summary)

        # Write session summary to metrics file in JSONL format
        summary_entry = {
            "session_id": self.session_id,
            "event_type": "session_summary",
            "timestamp": end_time.isoformat(),
            "start_time": self.start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "duration_seconds": round(duration_seconds, 3),
            "total_turns": len(self.all_turns),
            "language": language,
            "avg_stt_latency_seconds": avg_stt,
            "avg_llm_latency_seconds": avg_llm,
            "avg_tts_latency_seconds": avg_tts,
            "avg_total_latency_seconds": avg_total
        }

        self._write_jsonl(self.metrics_file, summary_entry)

        # Shutdown async write task
        if self.use_async and self.write_task:
            self.write_queue.put_nowait(None)  # Signal shutdown
            # Don't await here - let it finish in background

        # Remove root logger handler to prevent logs from being written to this session file
        if hasattr(self, '_root_log_handler'):
            root_logger = logging.getLogger()
            root_logger.removeHandler(self._root_log_handler)
            self._root_log_handler.close()
