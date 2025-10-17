"""
Pytest configuration for the backend tests
"""

import sys
import os
from pathlib import Path
from unittest.mock import patch

# Add the backend directory to Python path so imports work
backend_dir = Path(__file__).parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

# Mock environment variables for testing
os.environ.update({
    'postgres_user': 'test_user',
    'postgres_password': 'test_password', 
    'postgres_db': 'test_db',
    'postgres_host': '127.0.0.1',
    'postgres_port': '5432',
    'mysql_host': '127.0.0.1',
    'mysql_port': '3306',
    'mysql_user': 'test_user',
    'mysql_password': 'test_password',
    'mysql_database': 'test_db',
    'ai_provider': 'test',
    'ai_model': 'test_model',
    'ai_api_key': 'test_key'
})

import pytest
import asyncio
from typing import AsyncGenerator

# Configure asyncio for pytest
@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()
