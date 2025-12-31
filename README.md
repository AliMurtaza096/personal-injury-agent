# Al-Muhami Voice AI Agent

**AI-Driven Personal Injury Intelligence Platform - Voice AI Layer**

Al-Muhami is a production-ready, multilingual voice AI agent that conducts initial consultations with personal injury accident victims. Built with LiveKit Agents framework v1.3, it provides a professional, empathetic intake experience available 24/7.

## Features

- **24/7 Automated Intake**: Handle calls anytime, no human agent required
- **Multilingual Support**: English, Spanish, and Arabic with automatic language detection
- **Natural Conversation**: Real-time voice interaction with low latency
- **Structured Data Collection**: Follows "Short Form" SOP to gather:
  - Full Name
  - Date of Accident
  - Location
  - Injuries (with Colossus-optimized questions)
  - Insurance Information
- **Empathetic & Professional**: Designed for accident victims with trauma-informed approach
- **Compliance Guardrails**: Never provides legal advice or makes promises about case outcomes
- **Production-Ready**: Docker support, proper logging, error handling

## Architecture

```
┌─────────────┐
│  User Call  │
│  (Phone/Web)│
└──────┬──────┘
       │ SIP/WebRTC
       ▼
┌─────────────────────────────────┐
│     LiveKit Gateway             │
└──────┬──────────────────────────┘
       │
       ▼
┌─────────────────────────────────┐
│  Al-Muhami Voice AI Agent       │
│                                 │
│  ┌──────────┐  ┌──────────┐   │
│  │ Deepgram │  │  OpenAI  │   │
│  │   STT    │→ │  GPT-4o  │   │
│  └──────────┘  └─────┬────┘   │
│                      │         │
│                      ▼         │
│               ┌──────────┐    │
│               │ElevenLabs│    │
│               │   TTS    │    │
│               └──────────┘    │
└─────────────────────────────────┘
```

## Technology Stack

- **LiveKit**: Real-time voice communication platform (WebRTC/SIP gateway)
- **LiveKit Agents v1.3**: Framework for building voice AI agents
- **Deepgram**: Speech-to-Text (STT) with Nova-2 model
- **OpenAI GPT-4o**: Conversation logic and reasoning (LLM)
- **ElevenLabs**: Natural Text-to-Speech (TTS)
- **Pydantic**: Type-safe configuration management
- **uv**: Fast Python package manager

## Project Structure

```
pii-agent/
├── src/                             # Main source directory
│   ├── __init__.py
│   ├── agent.py                     # Main entrypoint with CLI
│   │
│   ├── agents/                      # Agent definitions (behavior)
│   │   ├── __init__.py
│   │   └── intake_assistant.py     # IntakeAssistant class
│   │
│   ├── config/                      # Configuration
│   │   ├── __init__.py
│   │   ├── settings.py             # Pydantic settings
│   │   └── prompts.py              # System prompts
│   │
│   ├── session/                     # Session orchestration
│   │   ├── __init__.py
│   │   └── factory.py              # AgentSession factory
│   │
│   └── utils/                       # Utilities
│       ├── __init__.py
│       ├── state.py                # IntakeState dataclass
│       └── validators.py           # Data validation helpers
│
├── scripts/                         # Development scripts
│   ├── test_connection.py
│   └── setup.sh
│
├── tests/                           # Test files
│   └── __init__.py
│
├── .env.example                    # Environment variable template
├── .env                            # Your API keys (gitignored)
├── .gitignore
├── .dockerignore
├── Dockerfile                      # Production deployment
├── pyproject.toml                  # Dependencies (uv format)
├── uv.lock                         # Lockfile
└── README.md                       # This file
```

## Prerequisites

### Required Accounts & API Keys

You'll need API keys from the following services:

1. **LiveKit** (https://cloud.livekit.io/)
   - Create a project
   - Get: URL, API Key, API Secret

2. **OpenAI** (https://platform.openai.com/)
   - Get API key
   - Ensure GPT-4o access

3. **Deepgram** (https://console.deepgram.com/)
   - Get API key
   - Nova-2 model access

4. **ElevenLabs** (https://elevenlabs.io/)
   - Get API key
   - Choose a voice ID (recommended: Rachel for professional female voice)

### System Requirements

- Python 3.11 or higher
- `uv` package manager (https://github.com/astral-sh/uv)
- Docker (optional, for deployment)

## Installation

### 1. Install uv (if not already installed)

```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2. Clone the repository

```bash
git clone <your-repo-url>
cd pii-agent
```

### 3. Install dependencies

```bash
# Install all dependencies with uv
uv sync
```

This will:
- Create a virtual environment
- Install all packages from `pyproject.toml`
- Download required model files

### 4. Configure environment variables

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env and add your API keys
nano .env  # or use your preferred editor
```

Required environment variables:

```bash
# LiveKit Configuration
LIVEKIT_URL=wss://your-project.livekit.cloud
LIVEKIT_API_KEY=your_api_key_here
LIVEKIT_API_SECRET=your_api_secret_here

# OpenAI Configuration
OPENAI_API_KEY=sk-your_openai_api_key_here
OPENAI_MODEL=gpt-4o

# Deepgram Configuration
DEEPGRAM_API_KEY=your_deepgram_api_key_here

# ElevenLabs Configuration
ELEVENLABS_API_KEY=your_elevenlabs_api_key_here
ELEVENLABS_VOICE_ID=21m00Tcm4TlvDq8ikWAM  # Rachel voice

# Agent Configuration
AGENT_NAME=Al-Muhami
DEFAULT_LANGUAGE=en
LOG_LEVEL=INFO
```

## Running the Agent

### Development Mode

```bash
# Start the agent
uv run agent.py start

# Or using Python directly
./agent.py start
```

### Test API Connections (Optional)

```bash
uv run python scripts/test_connection.py
```

### CLI Commands

The agent supports the following commands:

- **`start`**: Connect to LiveKit and start accepting jobs
- **`download-files`**: Pre-download required model files

```bash
# Start the agent
uv run agent.py start

# Download models (done automatically in Docker)
uv run agent.py download-files
```

## Testing

### Test with LiveKit Playground

1. Go to https://cloud.livekit.io/
2. Navigate to your project
3. Open the "Agents" section
4. Use the built-in playground to test voice conversations

### Test with WebRTC

Use LiveKit's test interface to connect via browser and test voice interactions.

### Production: SIP Trunk Integration

For production phone call handling:

1. Configure a SIP trunk in LiveKit Console
2. Get a phone number from a SIP provider (e.g., Twilio, Telnyx)
3. Route calls to your LiveKit project
4. The agent will automatically handle incoming calls

## Deployment

### Docker Deployment

Build and run with Docker:

```bash
# Build the image
docker build -t al-muhami-agent .

# Run the container
docker run --env-file .env al-muhami-agent
```

### LiveKit Cloud Deployment

Deploy to LiveKit Cloud using the CLI:

```bash
# Install LiveKit CLI
npm install -g @livekit/cli

# Deploy the agent
lk agent deploy
```

The Dockerfile follows LiveKit's production best practices:
- Uses `uv` for fast dependency installation
- Pre-downloads models during build
- Runs as non-root user
- Optimized layer caching

## Configuration

### Agent Behavior

The agent is configured in `src/config/prompts.py`:

- **INTAKE_SYSTEM_PROMPT**: Main system prompt defining personality and behavior
- **GREETINGS**: Multilingual greeting messages
- **INJURY_DETAIL_QUESTIONS**: Colossus-optimized injury questions
- **CONVERSATION_TEMPLATES**: Empathy, clarification, and transition phrases
- **GUARDRAIL_RESPONSES**: Handling restricted questions

### Voice Selection

To change the voice:

1. Visit https://elevenlabs.io/voice-library
2. Find a voice you like
3. Copy the Voice ID
4. Update `ELEVENLABS_VOICE_ID` in your `.env` file

Recommended voices:
- **Rachel** (21m00Tcm4TlvDq8ikWAM): Professional female, American
- **Adam**: Professional male, American
- **Antoni**: Warm male, American

### Language Settings

Change default language in `.env`:

```bash
DEFAULT_LANGUAGE=en  # Options: en, es, ar
```

The agent will automatically detect and switch languages during conversation.

## Development

### Running Tests

```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov=src

# Run specific test
uv run pytest tests/test_agent.py
```

### Code Formatting

```bash
# Format code with black
uv run black src/ scripts/ tests/

# Lint with ruff
uv run ruff check src/ scripts/ tests/

# Type check with mypy
uv run mypy src/
```

## Troubleshooting

### "Missing or invalid API keys" error

**Solution**: Check your `.env` file. Ensure all API keys are set and don't contain placeholder values like `your_api_key_here`.

### "Connection failed" errors

**Solution**:
1. Verify your internet connection
2. Check API key validity (some keys may have expired)
3. Run `uv run python scripts/test_connection.py` to identify which service is failing

### High latency in responses

**Solution**:
1. Check your internet connection speed
2. Verify you're using `eleven_turbo_v2_5` model for ElevenLabs (in `src/session/factory.py`)
3. Consider using a LiveKit edge server closer to your location

## Next Steps

Once this Voice AI Agent is working:

1. **Backend Integration**: Add FastAPI backend with function calling
2. **Database**: Store intake data in PostgreSQL
3. **Magic Link**: Implement document upload flow
4. **Smart Chase**: Build T+0 to T+72 follow-up automation
5. **Dashboard**: Create attorney decision interface

## License

Proprietary - Famaash

## Support

For issues or questions, contact: ali@famaash.com

---

**Built with LiveKit Agents Framework v1.3**
**Deployed with uv package manager**
