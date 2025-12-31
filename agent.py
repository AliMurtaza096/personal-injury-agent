#!/usr/bin/env python3
"""
Wrapper script to run the Al-Muhami Voice AI Agent.

This script ensures the src module is properly imported.
"""

import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Import and run the main function
from src.agent import main

if __name__ == "__main__":
    main()
