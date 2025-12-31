#!/bin/bash
#
# Setup script for Al-Muhami Voice AI Agent
# Helps initialize the development environment quickly
#

set -e  # Exit on error

echo "======================================================"
echo "Al-Muhami Voice AI Agent - Setup"
echo "======================================================"
echo ""

# Check if uv is installed
if ! command -v uv &> /dev/null; then
    echo "❌ Error: 'uv' package manager is not installed"
    echo ""
    echo "Please install uv first:"
    echo "  macOS/Linux: curl -LsSf https://astral.sh/uv/install.sh | sh"
    echo "  Windows: powershell -c \"irm https://astral.sh/uv/install.ps1 | iex\""
    exit 1
fi

echo "✅ uv package manager found"
echo ""

# Check if .env file exists
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo "✅ .env file created"
    echo ""
    echo "⚠️  IMPORTANT: Edit .env and add your API keys before running the agent"
    echo "   Required API keys:"
    echo "   - LiveKit (URL, API Key, API Secret)"
    echo "   - OpenAI (API Key)"
    echo "   - Deepgram (API Key)"
    echo "   - ElevenLabs (API Key)"
    echo ""
else
    echo "✅ .env file already exists"
    echo ""
fi

# Install dependencies
echo "📦 Installing dependencies with uv..."
uv sync
echo "✅ Dependencies installed"
echo ""

# Test connections
echo "🔍 Testing API connections..."
echo ""
uv run python scripts/test_connection.py

echo ""
echo "======================================================"
echo "Setup Complete!"
echo "======================================================"
echo ""
echo "Next steps:"
echo "1. Ensure your .env file has valid API keys"
echo "2. Run the agent: uv run python -m agent.main"
echo "3. Test with LiveKit Playground"
echo ""
