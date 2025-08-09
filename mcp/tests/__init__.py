"""
Test Configuration and Setup
============================

This module sets up testing environment and provides common fixtures.
"""

import sys
import os
from pathlib import Path

# Add the mcp package to Python path for testing
mcp_root = Path(__file__).parent.parent
sys.path.insert(0, str(mcp_root))

# Test environment variables
os.environ["ENVIRONMENT"] = "testing"
os.environ["LOG_LEVEL"] = "DEBUG"
