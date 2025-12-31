# Session Logging and Metrics Documentation

## Overview

The Al-Muhami Voice AI Agent follows **industry best practices** for production-grade voice AI logging:

- **JSONL format** for machine-readable data (transcripts and metrics)
- **Correlation IDs** (session_id, turn_id) to link related events
- **UTC timestamps** for all events
- **Separation of concerns**: transcripts, performance metrics, and system logs
- **Complete log capture**: ALL framework and application logs in session.log

This makes it easy to analyze performance, build dashboards, and debug issues at scale.

## Quick Start

Each session automatically creates three files:
1. **transcript.jsonl** - User and assistant conversation (one message per line)
2. **performance.jsonl** - Latency metrics and performance data (one turn per line)
3. **session.log** - Complete system logs (ALL output from LiveKit + your app)

## The Three Pillars of Observability

### 1. Transcripts (The "What")
**File**: `transcript.jsonl`
**Format**: JSONL (JSON Lines)
**Purpose**: Conversation history with timestamps and correlation IDs

### 2. Performance Metrics (The "How Fast")
**File**: `performance.jsonl`
**Format**: JSONL
**Purpose**: Component latencies and performance data

### 3. System Logs (The "Why")
**File**: `session.log`
**Format**: Standard log format
**Purpose**: Debugging, errors, and lifecycle events

## File Structure

Each session gets a unique ID: `YYYYMMDD_HHMMSS_<8-char-hash>`

```
logs/
└── sessions/
    └── 20250131_143052_a7b3c9d1/
        ├── session.log          # System logs (errors, debug, lifecycle)
        ├── transcript.jsonl    # Conversation transcript (JSONL)
        └── performance.jsonl    # Performance metrics (JSONL)
```

## File Formats

### 1. Transcripts (`transcript.jsonl`)

Each line is a JSON object representing one message:

```json
{"session_id": "20250131_143052_a7b3c9d1", "turn_id": 1, "timestamp": "2025-01-31T14:30:56.123456+00:00", "role": "user", "text": "Hello, I was in a car accident"}
{"session_id": "20250131_143052_a7b3c9d1", "turn_id": 1, "timestamp": "2025-01-31T14:30:59.123456+00:00", "role": "assistant", "text": "I'm sorry to hear that. Can you tell me when the accident happened?"}
{"session_id": "20250131_143052_a7b3c9d1", "turn_id": 2, "timestamp": "2025-01-31T14:31:05.123456+00:00", "role": "user", "text": "It was yesterday around 3 PM"}
```

**Fields:**
- `session_id` - Unique session identifier (for joining with metrics)
- `turn_id` - Conversation turn number (1, 2, 3, ...)
- `timestamp` - ISO 8601 UTC timestamp
- `role` - Either "user" or "assistant"
- `text` - The actual transcript text

**Usage Example (Python):**
```python
import json

# Read all transcripts
with open("logs/sessions/20250131_143052_a7b3c9d1/transcript.jsonl") as f:
    transcripts = [json.loads(line) for line in f]

# Filter user messages
user_messages = [t for t in transcripts if t["role"] == "user"]

# Get conversation for turn 3
turn_3 = [t for t in transcripts if t["turn_id"] == 3]
```

### 2. Performance Metrics (`performance.jsonl`)

Each line is a JSON object with component latencies:

```json
{"session_id": "20250131_143052_a7b3c9d1", "turn_id": 1, "timestamp": "2025-01-31T14:30:59.123456+00:00", "user_text": "Hello, I was in a car accident", "assistant_text": "I'm sorry to hear that...", "stt_latency_ms": 1234.56, "eou_latency_ms": 45.67, "llm_latency_ms": 2345.67, "llm_ttft_ms": null, "tts_latency_ms": 987.65, "tts_ttfb_ms": null, "total_latency_ms": 4613.55}
{"session_id": "20250131_143052_a7b3c9d1", "turn_id": 2, "timestamp": "2025-01-31T14:31:08.123456+00:00", "user_text": "It was yesterday around 3 PM", "assistant_text": "Thank you. Where did the accident occur?", "stt_latency_ms": 1150.23, "eou_latency_ms": 42.10, "llm_latency_ms": 2200.45, "llm_ttft_ms": null, "tts_latency_ms": 950.12, "tts_ttfb_ms": null, "total_latency_ms": 4342.90}
```

At the end of the session, a summary entry is written:

```json
{"session_id": "20250131_143052_a7b3c9d1", "event_type": "session_summary", "timestamp": "2025-01-31T14:35:22.123456+00:00", "start_time": "2025-01-31T14:30:52.123456+00:00", "end_time": "2025-01-31T14:35:22.123456+00:00", "duration_seconds": 270.0, "total_turns": 8, "language": "en", "avg_stt_latency_ms": 1150.23, "avg_llm_latency_ms": 2200.45, "avg_tts_latency_ms": 950.12, "avg_total_latency_ms": 4500.80}
```

**Fields (per turn):**
- `session_id` - Session identifier
- `turn_id` - Turn number
- `timestamp` - When the turn completed
- `user_text` - What the user said
- `assistant_text` - What the assistant responded
- `stt_latency_ms` - Speech-to-Text processing time
- `eou_latency_ms` - End of Utterance detection time
- `llm_latency_ms` - LLM response generation time
- `llm_ttft_ms` - Time To First Token (planned feature)
- `tts_latency_ms` - Text-to-Speech synthesis time
- `tts_ttfb_ms` - Time To First Byte (planned feature)
- `total_latency_ms` - Total turn latency (all components combined)

**Fields (session summary):**
- `event_type`: "session_summary"
- `start_time`, `end_time`: Session start/end timestamps
- `duration_seconds`: Total session duration
- `total_turns`: Number of conversation turns
- `language`: Detected language (en, es, ar)
- `avg_*_latency_ms`: Average latencies across all turns

**Usage Example (Python with Pandas):**
```python
import json
import pandas as pd

# Load metrics into DataFrame
with open("logs/sessions/20250131_143052_a7b3c9d1/performance.jsonl") as f:
    metrics = [json.loads(line) for line in f if "turn_id" in json.loads(line)]

df = pd.DataFrame(metrics)

# Calculate statistics
print(df[["stt_latency_ms", "llm_latency_ms", "tts_latency_ms"]].describe())

# Find slowest turns
slowest = df.nlargest(3, "total_latency_ms")
print(slowest[["turn_id", "total_latency_ms", "llm_latency_ms"]])

# Plot latency over time
df.plot(x="turn_id", y=["stt_latency_ms", "llm_latency_ms", "tts_latency_ms"])
```

### 3. System Logs (`session.log`)

**Complete log capture** from ALL sources - includes LiveKit framework, libraries, and your application:

```
2025-01-31 14:30:52 - session.20250131_143052_a7b3c9d1 - INFO - ================================================================================
2025-01-31 14:30:52 - session.20250131_143052_a7b3c9d1 - INFO - New Session Started
2025-01-31 14:30:52 - session.20250131_143052_a7b3c9d1 - INFO - Session ID: 20250131_143052_a7b3c9d1
2025-01-31 14:30:52 - livekit.agents - INFO - Agent session started for room: intake-room-001
2025-01-31 14:30:52 - livekit.agents - DEBUG - input stream attached
2025-01-31 14:30:55 - session.20250131_143052_a7b3c9d1 - INFO - USER: Hello, I was in a car accident
2025-01-31 14:30:56 - src.agents.intake_assistant - INFO - STT detected language: 'en', Locked: False
2025-01-31 14:30:58 - session.20250131_143052_a7b3c9d1 - INFO - ASSISTANT: I'm sorry to hear that...
2025-01-31 14:35:22 - livekit.agents - INFO - closing agent session due to participant disconnect
2025-01-31 14:35:22 - session.20250131_143052_a7b3c9d1 - INFO - Session Ended
```

**What's captured:**
- ✅ LiveKit framework logs (agent lifecycle, room events, connections)
- ✅ Your application logs (language detection, business logic)
- ✅ Library logs (STT/LLM/TTS providers, plugins)
- ✅ User and assistant messages
- ✅ Errors and exceptions with full stack traces
- ✅ Debug information

**When to use:**
- Debugging unexpected behavior or errors
- Tracking the complete conversation flow
- Understanding what happened during a specific session
- Identifying framework issues vs application issues
- Correlating events across different components

## Key Features

### Correlation IDs

Every log entry includes:
- `session_id` - Links all data from a single call
- `turn_id` - Links transcript to metrics for a specific turn

This allows you to:
1. See what the user said that caused slow performance
2. Track a specific turn across all three files
3. Join data for analysis

**Example:**
```python
# Find what user said in slow turn
slow_turn = df[df["llm_latency_ms"] > 5000].iloc[0]
turn_id = slow_turn["turn_id"]

# Get the actual conversation
with open("transcript.jsonl") as f:
    transcripts = [json.loads(line) for line in f]

turn_transcript = [t for t in transcripts if t["turn_id"] == turn_id]
print(turn_transcript)
# Output: What did the user say that caused the 5s delay?
```

### UTC Timestamps

All timestamps use ISO 8601 format with UTC timezone:
```
2025-01-31T14:30:56.123456+00:00
```

**Why UTC?**
- No timezone confusion
- Easy to compare across sessions
- Standard for distributed systems

### Machine-Readable Format

JSONL (JSON Lines) makes it trivial to:
- Load into Pandas/NumPy for analysis
- Import into Elasticsearch/Loki for search
- Stream process large files
- Parse in any programming language

## Debugging Workflow

### Finding Performance Bottlenecks

1. **Load metrics into Pandas:**
   ```python
   import json
   import pandas as pd

   with open("performance.jsonl") as f:
       metrics = [json.loads(line) for line in f if "turn_id" in json.loads(line)]

   df = pd.DataFrame(metrics)
   ```

2. **Identify slow component:**
   ```python
   # Find turns where LLM is slow
   slow_llm = df[df["llm_latency_ms"] > 3000]
   print(slow_llm[["turn_id", "llm_latency_ms", "user_text"]])
   ```

3. **Check what triggered it:**
   ```python
   # Load transcripts to see what user said
   with open("transcript.jsonl") as f:
       transcripts = [json.loads(line) for line in f]

   turn_3_messages = [t for t in transcripts if t["turn_id"] == 3]
   ```

4. **Review system logs:**
   ```bash
   # Look for errors around that time
   grep "14:31" session.log
   ```

### Analyzing Trends

```python
import matplotlib.pyplot as plt

# Plot latency over time
df.plot(x="turn_id", y=["stt_latency_ms", "llm_latency_ms", "tts_latency_ms"],
        title="Component Latency by Turn")
plt.ylabel("Latency (ms)")
plt.show()

# Get summary statistics
print(df[["stt_latency_ms", "llm_latency_ms", "tts_latency_ms"]].describe())
```

## Best Practices

### 1. Don't Commit Logs
The `logs/` directory is in `.gitignore`. Never commit:
- Session logs (contain user data)
- Transcripts (privacy concern)
- Metrics (large volume)

### 2. Correlation IDs Are Critical
Always include `session_id` when:
- Reporting bugs
- Analyzing performance
- Debugging issues

### 3. Archive Old Sessions
Logs accumulate over time:
```bash
# Archive sessions older than 30 days
find logs/sessions -type d -mtime +30 -exec tar -czf {}.tar.gz {} \; -exec rm -rf {} \;
```

### 4. Monitor Disk Space
```bash
# Check logs directory size
du -sh logs/

# Count sessions
ls logs/sessions | wc -l
```

## Advanced Usage

### Loading All Sessions

```python
import json
from pathlib import Path
import pandas as pd

def load_all_metrics(logs_dir="logs/sessions"):
    """Load metrics from all sessions into one DataFrame."""
    all_metrics = []

    for session_dir in Path(logs_dir).iterdir():
        metrics_file = session_dir / "performance.jsonl"
        if metrics_file.exists():
            with open(metrics_file) as f:
                for line in f:
                    data = json.loads(line)
                    if "turn_id" in data:  # Skip summary entries
                        all_metrics.append(data)

    return pd.DataFrame(all_metrics)

# Analyze across all sessions
df_all = load_all_metrics()
print(f"Total turns analyzed: {len(df_all)}")
print(f"Average LLM latency: {df_all['llm_latency_ms'].mean():.2f}ms")
```

### Exporting to CSV

```python
# Convert JSONL to CSV for Excel analysis
import json
import csv

with open("performance.jsonl") as f_in, open("performance.csv", "w") as f_out:
    metrics = [json.loads(line) for line in f_in if "turn_id" in json.loads(line)]

    if metrics:
        writer = csv.DictWriter(f_out, fieldnames=metrics[0].keys())
        writer.writeheader()
        writer.writerows(metrics)
```

### Real-time Monitoring

```python
import json
import time

def tail_metrics(filepath):
    """Watch metrics file in real-time."""
    with open(filepath) as f:
        # Jump to end
        f.seek(0, 2)

        while True:
            line = f.readline()
            if line:
                data = json.loads(line)
                if "turn_id" in data:
                    print(f"Turn {data['turn_id']}: Total={data['total_latency_ms']:.0f}ms "
                          f"(STT={data['stt_latency_ms']:.0f}ms, "
                          f"LLM={data['llm_latency_ms']:.0f}ms, "
                          f"TTS={data['tts_latency_ms']:.0f}ms)")
            else:
                time.sleep(0.1)

# Usage
tail_metrics("logs/sessions/20250131_143052_a7b3c9d1/performance.jsonl")
```

## Future Enhancements

Planned features to implement:

1. **Time To First Token (TTFT)**
   - Track when LLM sends first token
   - Critical metric for perceived latency

2. **Time To First Byte (TTFB)**
   - Track when TTS starts streaming audio
   - Improves response time perception

3. **Observability Stack Integration**
   - Export to Prometheus for metrics
   - Send to Loki/Elasticsearch for logs
   - OpenTelemetry for distributed tracing

4. **Alerting**
   - Alert when latency exceeds thresholds
   - Notify on errors or failures

5. **Dashboard**
   - Grafana dashboard for real-time monitoring
   - Visualize trends and anomalies

## Troubleshooting

### Empty JSONL files
Check that `session_logger` is properly initialized in `agent.py` and passed to `IntakeAssistant`.

### Invalid JSON
Each line must be valid JSON. Use `json.loads()` to validate:
```python
import json

with open("performance.jsonl") as f:
    for i, line in enumerate(f, 1):
        try:
            json.loads(line)
        except json.JSONDecodeError as e:
            print(f"Invalid JSON on line {i}: {e}")
```

### Missing correlation IDs
Ensure all log entries include `session_id` and `turn_id` for proper correlation.

## Summary

This logging system follows **production-grade best practices**:

✅ **JSONL format** - Machine-readable, easy to analyze
✅ **Correlation IDs** - Link transcripts to metrics
✅ **UTC timestamps** - No timezone confusion
✅ **Separation of concerns** - Transcripts, metrics, system logs
✅ **Ready for scale** - Easy to integrate with observability tools

You can now:
- Analyze performance with Pandas
- Debug issues with correlation IDs
- Build dashboards with your data
- Scale to production monitoring
