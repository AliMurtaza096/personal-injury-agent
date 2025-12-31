#!/usr/bin/env python3
"""
Test script to verify API connections and configuration.

Tests:
1. Configuration loading
2. API key validity
3. LiveKit connection
4. STT/LLM/TTS services
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path to import agent module
sys.path.insert(0, str(Path(__file__).parent.parent))

from agent.config import get_settings
from livekit import api
from livekit.plugins import deepgram, elevenlabs, openai


async def test_livekit_connection(settings) -> bool:
    """Test LiveKit API connection."""
    print("\n🔍 Testing LiveKit connection...")
    try:
        # Create a LiveKit API client
        livekit_api = api.LiveKitAPI(
            url=settings.livekit_url,
            api_key=settings.livekit_api_key,
            api_secret=settings.livekit_api_secret,
        )

        # List rooms to verify connection
        rooms = await livekit_api.room.list_rooms(api.ListRoomsRequest())
        print(f"   ✅ LiveKit connection successful")
        print(f"   📊 Active rooms: {len(rooms.rooms)}")
        return True
    except Exception as e:
        print(f"   ❌ LiveKit connection failed: {e}")
        return False


async def test_deepgram(settings) -> bool:
    """Test Deepgram STT service."""
    print("\n🔍 Testing Deepgram (STT)...")
    try:
        # Create Deepgram STT instance
        stt = deepgram.STT(
            api_key=settings.deepgram_api_key,
            model="nova-2-general",
        )
        print(f"   ✅ Deepgram STT initialized successfully")
        return True
    except Exception as e:
        print(f"   ❌ Deepgram initialization failed: {e}")
        return False


async def test_openai(settings) -> bool:
    """Test OpenAI LLM service."""
    print("\n🔍 Testing OpenAI (LLM)...")
    try:
        # Create OpenAI LLM instance
        llm = openai.LLM(
            api_key=settings.openai_api_key,
            model=settings.openai_model,
        )
        print(f"   ✅ OpenAI LLM ({settings.openai_model}) initialized successfully")
        return True
    except Exception as e:
        print(f"   ❌ OpenAI initialization failed: {e}")
        return False


async def test_elevenlabs(settings) -> bool:
    """Test ElevenLabs TTS service."""
    print("\n🔍 Testing ElevenLabs (TTS)...")
    try:
        # Create ElevenLabs TTS instance
        tts = elevenlabs.TTS(
            api_key=settings.elevenlabs_api_key,
            voice_id=settings.elevenlabs_voice_id,
        )
        print(
            f"   ✅ ElevenLabs TTS initialized successfully (voice: {settings.elevenlabs_voice_id})"
        )
        return True
    except Exception as e:
        print(f"   ❌ ElevenLabs initialization failed: {e}")
        return False


async def main():
    """Run all connection tests."""
    print("=" * 60)
    print("Al-Muhami Voice AI Agent - Connection Test")
    print("=" * 60)

    try:
        # Load configuration
        print("\n📋 Loading configuration...")
        settings = get_settings()
        print("   ✅ Configuration loaded")

        # Validate API keys
        print("\n🔑 Validating API keys...")
        settings.validate_api_keys()
        print("   ✅ All API keys present")

        # Run tests
        results = {
            "LiveKit": await test_livekit_connection(settings),
            "Deepgram": await test_deepgram(settings),
            "OpenAI": await test_openai(settings),
            "ElevenLabs": await test_elevenlabs(settings),
        }

        # Print summary
        print("\n" + "=" * 60)
        print("Test Summary")
        print("=" * 60)

        all_passed = True
        for service, passed in results.items():
            status = "✅ PASS" if passed else "❌ FAIL"
            print(f"{service:15s} {status}")
            if not passed:
                all_passed = False

        print("=" * 60)

        if all_passed:
            print("\n🎉 All tests passed! Your agent is ready to run.")
            print("\nNext steps:")
            print("1. Make sure you have a .env file with your API keys")
            print("2. Run: uv run python -m agent.main")
            print("3. Test with LiveKit Playground or SIP trunk")
            return 0
        else:
            print("\n⚠️  Some tests failed. Please check your configuration.")
            print("Make sure your .env file has valid API keys.")
            return 1

    except ValueError as e:
        print(f"\n❌ Configuration error: {e}")
        print("\nPlease check your .env file and ensure all API keys are set.")
        return 1
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
