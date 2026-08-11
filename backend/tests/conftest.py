"""
backend/tests/conftest.py
--------------------------
pytest fixtures shared across all backend test files.
"""

import sys
import os
import pytest

# Ensure backend/ is on the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def app():
    """Return the FastAPI app with lifespan suppressed for unit tests."""
    from unittest.mock import patch, AsyncMock

    # Suppress the startup lifespan (DB init, data seeding, scheduler)
    # so tests run without IBM Cloud credentials
    with patch("main.lifespan", new=_noop_lifespan):
        from main import app as fastapi_app
        return fastapi_app


from contextlib import asynccontextmanager

@asynccontextmanager
async def _noop_lifespan(app):
    yield


@pytest.fixture(scope="session")
def client(app):
    return TestClient(app)


@pytest.fixture
def mock_granite(monkeypatch):
    """
    Replace GraniteClient.generate() with a deterministic stub.
    Use this in all agent unit tests so they don't need IBM credentials.
    """
    from llm.granite_client import GraniteClient

    def fake_generate(self, prompt, **kwargs):
        return f"[TEST_LLM] Response for prompt[:50]='{prompt[:50]}'"

    monkeypatch.setattr(GraniteClient, "generate", fake_generate)
